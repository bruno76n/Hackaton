"""Endpoints del panel para encargos: crear, ver (sondeo), editar, aprobar, cancelar y CSV.

Es la puerta: valida, llama a lo de abajo y arma la respuesta. Las etiquetas en
español (estados, horas, teléfonos) salen ya listas para que el panel no formatee
nada. Contratos en docs/12-api.md.
"""

import csv
import io
from datetime import datetime, timedelta
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks, File, Form, Query, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app import dispatcher, reading
from app.api.access import CallerDep
from app.api.errors import ApiError
from app.core import messages, phones, slots
from app.core.review import PersonInput
from app.db import repo
from app.reader.files import ALLOWED_EXTENSIONS, extension

router = APIRouter(prefix="/v1/tasks")


def _settings(request: Request):
    return request.app.state.settings


async def _own_task(task_id: UUID, caller) -> dict:
    task = await repo.get_task(task_id, caller.code)
    if task is None:
        raise ApiError("not_found")
    return task


# ---------- Crear y listar ----------


@router.post("", status_code=202)
async def create_task(
    request: Request,
    background: BackgroundTasks,
    caller: CallerDep,
    business_name: Annotated[str, Form(max_length=200)] = "",
    request_text: Annotated[str, Form(max_length=4000)] = "",
    file: Annotated[UploadFile | None, File()] = None,
) -> dict:
    settings = _settings(request)
    if not request_text.strip():
        raise ApiError("validation", "Escribe qué necesitas que haga Ronda.")
    file_name, data = None, None
    if file is not None and file.filename:
        file_name = file.filename
        if extension(file_name) not in ALLOWED_EXTENSIONS:
            raise ApiError("file_unreadable")
        data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
        if len(data) > settings.max_upload_mb * 1024 * 1024:
            raise ApiError(
                "file_too_large",
                messages.ERRORS["file_too_large"].format(mb=settings.max_upload_mb),
            )
    task_id = await repo.create_task(
        code=caller.code,
        source="panel",
        business_name=business_name.strip(),
        request_text=request_text.strip(),
        file_name=file_name,
    )
    background.add_task(
        reading.read_task,
        task_id,
        reader=request.app.state.reader,
        settings=settings,
        business_name=business_name.strip(),
        request_text=request_text.strip(),
        file_name=file_name,
        file_data=data,
    )
    return {"id": str(task_id), "status": "reading"}


@router.get("")
async def list_tasks(caller: CallerDep) -> list[dict]:
    rows = await repo.list_tasks(caller.code, limit=10)
    return [
        {
            "id": str(row["id"]),
            "status": row["status"],
            "business_name": row["business_name"],
            "goal_summary": row["goal_summary"],
            "counts": row["counts"],
            "summary_line": messages.summary_line(row["counts"]) if row["counts"] else "",
            "created_at": row["created_at"].isoformat(),
        }
        for row in rows
    ]


# ---------- Ver (lo que sondea el panel) ----------


@router.get("/{task_id}")
async def get_task(
    request: Request, task_id: UUID, caller: CallerDep, after_event: int = Query(0, ge=0)
) -> dict:
    task = await _own_task(task_id, caller)
    return await task_view(task, after_event, _settings(request).business_tz)


async def task_view(task: dict, after_event: int, tz: str) -> dict:
    now = datetime.now(ZoneInfo("UTC"))
    people = await repo.get_people(task["id"])
    slot_rows = await repo.get_slots(task["id"])
    events = await repo.get_events(task["id"], after_event)
    counts = await repo.count_people_by_status(task["id"])
    slot_labels = {s["id"]: slots.moment_label(s["starts_at"], tz, now) for s in slot_rows}
    callable_count = counts.get("queued", 0) if task["status"] == "review" else None
    return {
        "id": str(task["id"]),
        "status": task["status"],
        "business_name": task["business_name"],
        "request_text": task["request_text"],
        "kind": task["kind"],
        "goal_summary": task["goal_summary"],
        "agent_instructions": task["agent_instructions"],
        "slot_minutes": task["slot_minutes"],
        "read_notes": task["read_notes"],
        "file_name": task["file_name"],
        "callable_count": callable_count,
        "people": [_person_view(p, slot_labels, tz, now) for p in people],
        "slots": [
            {
                "id": str(s["id"]),
                "code": s["code"],
                "starts_at": s["starts_at"].isoformat(),
                "label": slot_labels[s["id"]],
                "status": s["status"],
            }
            for s in slot_rows
        ],
        "counts": {"total": sum(n for st, n in counts.items() if st != "excluded"), **counts},
        "summary_line": messages.summary_line(counts),
        "events": [
            {"id": e["id"], "kind": e["kind"], "text": e["text"], "at": e["created_at"].isoformat()}
            for e in events
        ],
        "next_cursor": events[-1]["id"] if events else after_event,
    }


def _person_view(p: dict, slot_labels: dict, tz: str, now: datetime) -> dict:
    original = p["original_at"]
    return {
        "id": str(p["id"]),
        "position": p["position"],
        "name": p["name"],
        "phone_raw": p["phone_raw"],
        "phone_e164": p["phone_e164"],
        "phone_display": phones.display(p["phone_e164"]) if p["phone_e164"] else p["phone_raw"],
        "original_at": original.isoformat() if original else None,
        "original_label": slots.moment_label(original, tz, now) if original else "",
        "note": p["note"],
        "included": p["included"],
        "status": p["status"],
        "status_label": messages.STATUS_LABELS[p["status"]],
        "new_slot_label": slot_labels.get(p["new_slot_id"], ""),
        "outcome_note": p["outcome_note"],
        "summary": p["summary"] or "",
        "duration_s": p["duration_s"],
        "issues": p["issues"],
    }


# ---------- Editar (solo en revisión) ----------


class TaskPatch(BaseModel):
    business_name: str | None = Field(None, max_length=200)
    goal_summary: str | None = Field(None, max_length=1000)
    agent_instructions: str | None = Field(None, max_length=4000)
    slot_minutes: int | None = Field(None, ge=5, le=240)


@router.patch("/{task_id}")
async def patch_task(request: Request, task_id: UUID, body: TaskPatch, caller: CallerDep) -> dict:
    task = await _own_task(task_id, caller)
    if not await repo.update_task_fields(task_id, body.model_dump(exclude_none=True)):
        raise ApiError("invalid_state")
    return await task_view(await repo.get_task(task["id"]), 0, _settings(request).business_tz)


class PersonEdit(BaseModel):
    id: UUID | None = None
    name: str = Field("", max_length=200)
    phone: str = Field("", max_length=40)
    original_at: datetime | None = None
    note: str = Field("", max_length=500)
    include: bool = True


@router.put("/{task_id}/people")
async def put_people(
    request: Request, task_id: UUID, body: list[PersonEdit], caller: CallerDep
) -> dict:
    settings = _settings(request)
    task = await _own_task(task_id, caller)
    if len(body) > settings.max_people_per_task:
        raise ApiError("validation", messages.LIMIT_PEOPLE.format(max=settings.max_people_per_task))
    inputs = [PersonInput(p.name, p.phone, _aware(p.original_at, settings), p.note, p.include)
              for p in body]  # fmt: skip
    reviewed = await reading.review(inputs, settings)
    try:
        await repo.replace_people(task_id, reviewed, [p.id for p in body])
    except repo.NotEditable as exc:
        raise ApiError("invalid_state") from exc
    return await task_view(task, 0, settings.business_tz)


class SlotEdit(BaseModel):
    starts_at: datetime | None = None
    from_: datetime | None = Field(None, alias="from")
    to: datetime | None = None


@router.put("/{task_id}/slots")
async def put_slots(
    request: Request, task_id: UUID, body: list[SlotEdit], caller: CallerDep
) -> dict:
    settings = _settings(request)
    task = await _own_task(task_id, caller)
    minutes = task["slot_minutes"]
    ranges = []
    for item in body:
        if item.starts_at:
            start = _aware(item.starts_at, settings)
            ranges.append((start, start + timedelta(minutes=minutes)))
        elif item.from_ and item.to:
            ranges.append((_aware(item.from_, settings), _aware(item.to, settings)))
        else:
            raise ApiError("validation", "Cada horario necesita una hora de inicio.")
    expanded, truncated = slots.expand_ranges(ranges, minutes, settings.max_slots_per_task)
    if truncated:
        raise ApiError("validation", messages.LIMIT_SLOTS.format(max=settings.max_slots_per_task))
    try:
        await repo.replace_slots(task_id, expanded)
    except repo.NotEditable as exc:
        raise ApiError("invalid_state") from exc
    return await task_view(task, 0, settings.business_tz)


def _aware(moment: datetime | None, settings) -> datetime | None:
    """Una hora sin zona se toma en la zona del negocio."""
    if moment is not None and moment.tzinfo is None:
        return moment.replace(tzinfo=ZoneInfo(settings.business_tz))
    return moment


# ---------- Aprobar y cancelar ----------


class Approve(BaseModel):
    confirm_count: int = Field(ge=0)


@router.post("/{task_id}/approve")
async def approve_task(request: Request, task_id: UUID, body: Approve, caller: CallerDep) -> dict:
    settings = _settings(request)
    task = await _own_task(task_id, caller)
    try:
        await dispatcher.approve(task, body.confirm_count, settings, request.app.state.voice)
    except dispatcher.Rejected as exc:
        raise ApiError(exc.code, exc.message) from exc
    return await task_view(await repo.get_task(task_id), 0, settings.business_tz)


@router.post("/{task_id}/cancel")
async def cancel_task(request: Request, task_id: UUID, caller: CallerDep) -> dict:
    await _own_task(task_id, caller)
    if not await repo.cancel_task(task_id):
        raise ApiError("invalid_state")
    return await task_view(await repo.get_task(task_id), 0, _settings(request).business_tz)


# ---------- Lista resuelta en CSV ----------


@router.get("/{task_id}/result.csv")
async def result_csv(request: Request, task_id: UUID, caller: CallerDep) -> Response:
    task = await _own_task(task_id, caller)
    view = await task_view(task, 0, _settings(request).business_tz)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        ["Nombre", "Teléfono", "Cita original", "Resultado", "Horario nuevo", "Nota", "Resumen"]
    )
    for p in view["people"]:
        writer.writerow(
            [
                p["name"], p["phone_display"], p["original_label"], p["status_label"],
                p["new_slot_label"], p["outcome_note"], p["summary"],
            ]
        )  # fmt: skip
    body = "﻿" + out.getvalue()  # BOM para que Excel lea los acentos
    return Response(
        body.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ronda-resultado.csv"'},
    )
