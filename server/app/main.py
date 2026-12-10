"""Punto de entrada del servidor de Ronda: crea la app, CORS, errores, rutas y el arranque.

Al arrancar abre la base, aplica el esquema y carga los códigos de acceso. Los
paneles de Deska mandan `Origin: null`, por eso CORS responde `*` (no hay cookies).
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.access import CallerDep
from app.api.errors import install_error_handlers
from app.config import get_settings
from app.db import repo
from app.db.pool import apply_schema, close_pool, open_pool


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    pool = await open_pool(settings.effective_database_url)
    await apply_schema(pool)
    await repo.sync_access_codes(settings.parsed_access_codes())
    yield
    await close_pool()


app = FastAPI(title="Ronda", lifespan=lifespan, docs_url=None, redoc_url=None)
install_error_handlers(app)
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
        "safe_mode": settings.demo_safe_mode,
    }
