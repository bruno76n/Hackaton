"""La app web de Ronda: el mismo panel de Deska servido por el servidor.

`server/web/` es una copia de `panel/` (la hace `scripts/sync-web.sh`) más el SDK
web en `__deska/sdk.js`. Va antes del MCP montado en «/». Sin caché larga, para
que cada despliegue se vea al recargar. Ver docs/32-diseno.md («Las dos formas»).
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

WEB_DIR = Path(__file__).resolve().parents[1] / "web"
NO_CACHE = {"Cache-Control": "no-cache"}
FOLDERS = ("css", "js", "fonts", "assets")


class _NoCacheFiles(StaticFiles):
    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers.update(NO_CACHE)
        return response


def install(app: FastAPI) -> None:
    """`GET /`, `GET /__deska/sdk.js` y los archivos estáticos del panel."""
    if not (WEB_DIR / "index.html").exists():
        return  # sin la copia del panel (no debería pasar en Railway): solo la API

    @app.get("/", include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(WEB_DIR / "index.html", headers=NO_CACHE)

    @app.get("/__deska/sdk.js", include_in_schema=False)
    async def sdk() -> FileResponse:
        return FileResponse(WEB_DIR / "__deska" / "sdk.js", headers=NO_CACHE)

    for folder in FOLDERS:
        if (WEB_DIR / folder).is_dir():
            app.mount(f"/{folder}", _NoCacheFiles(directory=WEB_DIR / folder), name=folder)
