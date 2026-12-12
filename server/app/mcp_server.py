"""Servidor MCP de Ronda: herramientas para que un agente cree, lance y siga una ronda.

Se monta en la misma app en `/mcp` (Streamable HTTP, SDK oficial de MCP v2). No
tiene lógica propia: cada herramienta llama a las mismas funciones que `/v1/`
(mismos topes, modo seguro y estados). La entrada pasa por `AccessGuard`, que exige
`X-Access-Code` como el panel; cada encargo es del código que lo creó. Para los
clientes que no mandan encabezados (los conectores de Claude en la web), el código
también puede ir en la dirección, `/mcp/<código>`: `CodeInPath` lo pasa al encabezado.
Nombres y descripciones en inglés (los lee el agente); mensajes en español.
Ver docs/40-mcp.md.
"""

import asyncio
import re
from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any, Literal
from urllib.parse import unquote, urlsplit
from uuid import UUID

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field
from starlette.types import ASGIApp, Receive, Scope, Send

from app import dispatcher, reading
from app.api.errors import error_response
from app.core import messages
from app.core.models import ReadPerson
from app.core.review import PersonInput
from app.db import repo
from app.task_view import task_view

ACCESS_HEADER = "x-access-code"
MCP_PATH = "/mcp"
MAX_WAIT_S = 25
WAIT_STEP_S = 1.0

INSTRUCTIONS = (
    "Ronda calls a list of people by phone with a voice agent and records what each one "
    "said. Flow: create_task with the people and the request, show the resulting list to "
    "the user, call start_calls only after the user explicitly confirms, then follow the "
    "round with wait_for_updates until the status is done, and report the summary_line. "
    "All texts returned are in Spanish; relay them as they are."
)


class Person(BaseModel):
    name: str = Field(max_length=200)
    phone: str = Field(max_length=40, description="Phone number as written; Mexico by default.")
    original_at: datetime | None = Field(
        None,
        description="Their current appointment, ISO 8601. Without timezone it is taken in "
        "the business timezone (America/Mexico_City).",
    )
    note: str = Field("", max_length=500, description="Reason for the appointment, etc.")


class FreeRange(BaseModel):
    start: datetime = Field(description="ISO 8601; business timezone if none.")
    end: datetime


def build_mcp(get_state: Callable[[], Any]) -> MCPServer:
    """Crea el servidor MCP. `get_state` regresa `app.state` (ajustes, lector y voz)."""
    mcp = MCPServer("ronda", title="Ronda", instructions=INSTRUCTIONS)

    async def own_task(ctx: Context, task_id: str) -> dict[str, Any]:
        code = caller_code(ctx)
        try:
            task = await repo.get_task(UUID(task_id), code)
        except ValueError:
            task = None
        if task is None:
            raise ToolError(messages.ERRORS["not_found"])
        return task

    @mcp.tool(annotations=ToolAnnotations(destructive_hint=False, open_world_hint=False))
    async def create_task(
        business_name: Annotated[str, Field(max_length=200, description="Who is calling.")],
        request_text: Annotated[
            str, Field(min_length=1, max_length=4000, description="What to tell each person.")
        ],
        people: Annotated[list[Person], Field(min_length=1, max_length=20)],
        ctx: Context,
        free_ranges: Annotated[
            list[FreeRange] | None,
            Field(description="Free time ranges to offer when moving appointments."),
        ] = None,
        slot_minutes: Annotated[int | None, Field(ge=5, le=240)] = None,
        kind: Literal["confirm", "reschedule", "notify", "other"] | None = None,
        goal_summary: Annotated[str | None, Field(max_length=1000)] = None,
        agent_instructions: Annotated[str | None, Field(max_length=4000)] = None,
    ) -> dict[str, Any]:
        """Create a calling round, ready for review. No calls are made yet.

        Anything omitted (kind, goal_summary, agent_instructions, free_ranges) is worked
        out from request_text. Returns the task: show the people (status_label and issues)
        and callable_count to the user before start_calls.
        """
        state = get_state()
        try:
            task_id = await reading.create_from_list(
                code=caller_code(ctx),
                reader=state.reader,
                settings=state.settings,
                business_name=business_name.strip(),
                request_text=request_text.strip(),
                people=[ReadPerson(p.name, p.phone, p.original_at, p.note) for p in people],
                free_ranges=None
                if free_ranges is None
                else [(r.start, r.end) for r in free_ranges],
                slot_minutes=slot_minutes,
                kind=kind,
                goal_summary=goal_summary,
                agent_instructions=agent_instructions,
            )
        except reading.ListNotUsable as exc:
            raise ToolError(str(exc)) from exc
        return await task_view(await repo.get_task(task_id), 0, state.settings.business_tz)

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def get_task(task_id: str, ctx: Context, after_event: int = 0) -> dict[str, Any]:
        """Get the full state of a task: people, slots, counts, summary and events."""
        task = await own_task(ctx, task_id)
        return await task_view(task, max(after_event, 0), get_state().settings.business_tz)

    @mcp.tool(
        annotations=ToolAnnotations(
            destructive_hint=False, idempotent_hint=True, open_world_hint=False
        )
    )
    async def exclude_people(
        task_id: str,
        positions: Annotated[
            list[Annotated[int, Field(ge=1, le=100)]],
            Field(max_length=100, description="People's position numbers; [] includes everyone."),
        ],
        ctx: Context,
    ) -> dict[str, Any]:
        """Leave these people (by position) out of the calls; everyone else is included.

        Only while the task is in review. Returns the task with the new callable_count.
        """
        state = get_state()
        task = await own_task(ctx, task_id)
        left_out = set(positions)
        people = await repo.get_people(task["id"])
        inputs = [
            PersonInput(p["name"], p["phone_raw"], p["original_at"], p["note"],
                        p["position"] not in left_out)
            for p in people
        ]  # fmt: skip
        try:
            await reading.edit_people(task["id"], inputs, [p["id"] for p in people], state.settings)
        except repo.NotEditable as exc:
            raise ToolError(messages.ERRORS["invalid_state"]) from exc
        return await task_view(task, 0, state.settings.business_tz)

    @mcp.tool(annotations=ToolAnnotations(destructive_hint=True, open_world_hint=True))
    async def start_calls(
        task_id: str,
        confirm_count: Annotated[int, Field(ge=1, description="Must equal callable_count.")],
        ctx: Context,
    ) -> dict[str, Any]:
        """Start the phone calls of a task in review.

        Show the list to the user and get explicit confirmation before calling this.
        Real phone calls will be made.
        """
        state = get_state()
        task = await own_task(ctx, task_id)
        try:
            await dispatcher.approve(task, confirm_count, state.settings, state.voice)
        except dispatcher.Rejected as exc:
            raise ToolError(exc.message or messages.ERRORS[exc.code]) from exc
        return await task_view(await repo.get_task(task["id"]), 0, state.settings.business_tz)

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def wait_for_updates(
        task_id: str,
        ctx: Context,
        after_event: Annotated[int, Field(ge=0, description="next_cursor from before.")] = 0,
        timeout_s: Annotated[int, Field(ge=1, le=MAX_WAIT_S)] = 20,
    ) -> dict[str, Any]:
        """Wait until there are new events in a task (or timeout_s passes).

        Returns the new events, the counts, each person's result so far, and next_cursor
        to pass as after_event next time. Keep calling while status is "calling".
        """
        task = await own_task(ctx, task_id)
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout_s
        while not await repo.get_events(task["id"], after_event) and loop.time() < deadline:
            if task["status"] not in ("reading", "calling"):
                break
            await asyncio.sleep(WAIT_STEP_S)
            task = await repo.get_task(task["id"])
        view = await task_view(task, after_event, get_state().settings.business_tz)
        return {
            "status": view["status"],
            "counts": view["counts"],
            "summary_line": view["summary_line"],
            "people": [
                {
                    k: p[k]
                    for k in (
                        "position",
                        "name",
                        "phone_display",
                        "status",
                        "status_label",
                        "new_slot_label",
                        "outcome_note",
                    )
                }
                | {"answered": p["call_started_at"] is not None}
                for p in view["people"]
            ],  # fmt: skip
            "events": view["events"],
            "next_cursor": view["next_cursor"],
        }

    @mcp.tool(annotations=ToolAnnotations(destructive_hint=True, open_world_hint=False))
    async def cancel_task(task_id: str, ctx: Context) -> dict[str, Any]:
        """Stop a task: pending people are not called; calls in progress finish on their own."""
        task = await own_task(ctx, task_id)
        if not await repo.cancel_task(task["id"]):
            raise ToolError(messages.ERRORS["invalid_state"])
        return await task_view(await repo.get_task(task["id"]), 0, get_state().settings.business_tz)

    return mcp


def http_app(mcp: MCPServer, public_base_url: str) -> ASGIApp:
    """La app HTTP del MCP, detrás de `AccessGuard`. Crea también `mcp.session_manager`.

    Sin sesiones (`stateless_http`) y con respuestas JSON: cada llamada es un POST
    suelto. Solo acepta el host público y localhost (protección contra DNS rebinding).
    """
    host = urlsplit(public_base_url).netloc if public_base_url else ""
    allowed = ["127.0.0.1:*", "localhost:*", *([host, f"{host}:*"] if host else [])]
    return CodeInPath(
        AccessGuard(
            mcp.streamable_http_app(
                stateless_http=True,
                json_response=True,
                transport_security=TransportSecuritySettings(allowed_hosts=allowed),
            )
        )
    )


def caller_code(ctx: Context) -> str:
    """El código ya lo validó `AccessGuard`; aquí solo se lee para saber de quién es el encargo."""
    code = ((ctx.headers or {}).get(ACCESS_HEADER) or "").strip()
    if not code:
        raise ToolError(messages.ERRORS["unauthorized"])
    return code


class AccessGuard:
    """Antes del MCP: exige un código de acceso activo y responde 404 a cualquier otra ruta.

    Va montado al final de la app, así que recibe todo lo que no atendieron las rutas
    de `/v1/` y de Retell; lo que no sea `/mcp` regresa el mismo 404 en JSON de la API.
    """

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        if scope["path"].rstrip("/") != MCP_PATH:
            await error_response("not_found")(scope, receive, send)
            return
        headers = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope["headers"]}
        code = headers.get(ACCESS_HEADER, "").strip()
        if not code or await repo.get_active_code_label(code) is None:
            await error_response("unauthorized")(scope, receive, send)
            return
        await self.app(scope, receive, send)


class CodeInPath:
    """Antes de `AccessGuard`: `/mcp/<código>` (con o sin diagonal final) se atiende como
    `/mcp` con ese código en `X-Access-Code`. La validación es la misma de siempre.

    Existe porque los conectores de Claude en la web solo piden una dirección y no
    mandan encabezados. El access log lo tapa (`hide_code_in_path`).
    """

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"].startswith(MCP_PATH + "/"):
            code = unquote(scope["path"][len(MCP_PATH) + 1 :].rstrip("/"))
            if code and "/" not in code:
                headers = [(k, v) for k, v in scope["headers"] if k.lower() != b"x-access-code"]
                headers.append((ACCESS_HEADER.encode(), code.encode("latin-1", "replace")))
                scope = {**scope, "path": MCP_PATH, "raw_path": MCP_PATH.encode(),
                         "headers": headers}  # fmt: skip
        await self.app(scope, receive, send)


def hide_code_in_path(text: str) -> str:
    """`/mcp/<código>` → `/mcp/***`, para que el código no quede en los logs."""
    return re.sub(r"(/mcp/)[^/?\s\"]+", r"\1***", text)
