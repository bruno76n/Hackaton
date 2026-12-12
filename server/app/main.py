"""Punto de entrada del servidor de Ronda: crea la app, CORS, errores, rutas y el arranque.

Al arrancar abre la base, aplica el esquema, carga los códigos de acceso, crea el
lector y la voz (si hay llaves) y lanza el barrido cada 20 s. Los paneles de Deska
mandan `Origin: null`, por eso CORS responde `*` (no hay cookies).
"""

import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import dispatcher, mcp_server, web
from app.api import retell_functions, retell_webhook, tasks
from app.api.access import CallerDep
from app.api.errors import install_error_handlers
from app.config import Settings, get_settings
from app.core import slots
from app.db import repo
from app.db.pool import apply_schema, close_pool, open_pool
from app.reader.claude import ClaudeReader
from app.voice.retell import RetellVoice, telnyx_sip_headers

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("ronda")


class HideAccessCode(logging.Filter):
    """El access log de uvicorn escribe la ruta; con `/mcp/<código>` dejaría el código."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(
                mcp_server.hide_code_in_path(a) if isinstance(a, str) else a for a in record.args
            )
        return True


logging.getLogger("uvicorn.access").addFilter(HideAccessCode())


def build_reader(settings: Settings) -> ClaudeReader | None:
    if not settings.ronda_anthropic_api_key:
        log.warning("Falta RONDA_ANTHROPIC_API_KEY: el lector no funcionará")
        return None
    return ClaudeReader(settings.ronda_anthropic_api_key, settings.reader_model)


def build_voice(settings: Settings) -> RetellVoice | None:
    if not settings.retell_api_key:
        log.warning("Falta RETELL_API_KEY: no se harán llamadas")
        return None
    return RetellVoice(
        api_key=settings.retell_api_key,
        from_number=settings.retell_from_number,
        agent_id=settings.retell_agent_id,
        sip_headers=telnyx_sip_headers(settings.telnyx_sip_username),
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    pool = await open_pool(settings.effective_database_url)
    await apply_schema(pool)
    await repo.sync_access_codes(settings.parsed_access_codes())
    app.state.settings = settings
    app.state.reader = build_reader(settings)
    app.state.voice = build_voice(settings)
    sweeper = asyncio.create_task(dispatcher.sweep_forever(settings, lambda: app.state.voice))
    async with mcp.session_manager.run():  # el MCP montado no corre su propio arranque
        yield
    sweeper.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await sweeper
    await close_pool()


app = FastAPI(title="Ronda", lifespan=lifespan, docs_url=None, redoc_url=None)
install_error_handlers(app)
app.include_router(tasks.router)
app.include_router(retell_functions.router)
app.include_router(retell_webhook.router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["X-Access-Code", "Content-Type"],
    max_age=600,
)


@app.get("/health")
async def health() -> dict:
    return {"ok": True, "version": get_settings().version}


@app.get("/v1/me")
async def me(caller: CallerDep) -> dict:
    settings = get_settings()
    return {
        "label": caller.label,
        "product_name": settings.product_name,
        "limits": {
            "max_people_per_task": settings.max_people_per_task,
            "max_tasks_per_code_per_day": settings.max_tasks_per_code_per_day,
            "max_slots_per_task": settings.max_slots_per_task,
            "max_upload_mb": settings.max_upload_mb,
        },
        "calling_hours": settings.calling_hours.replace("-", "–"),
        "calling_hours_label": slots.hours_label(*settings.calling_window),
        "max_attempts_per_person": dispatcher.MAX_ATTEMPTS_PER_PERSON,
        "safe_mode": settings.demo_safe_mode,
    }


# La app web (el mismo panel) va antes del MCP, que se monta en «/».
web.install(app)

# MCP para agentes (docs/40-mcp.md). Va al final porque se monta en "/": recibe lo
# que no atendieron las rutas de arriba y solo sirve `/mcp`.
mcp = mcp_server.build_mcp(lambda: app.state)
app.mount("/", mcp_server.http_app(mcp, get_settings().public_base_url))
