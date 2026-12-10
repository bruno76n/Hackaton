"""Acceso por código: la dependencia que exige `X-Access-Code` en toda ruta `/v1/*`.

Los códigos no son llaves de API; solo dejan usar el demo con sus topes. Cada
encargo pertenece al código que lo creó. Ver docs/50-seguridad-y-limites.md.
"""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header

from app.api.errors import ApiError
from app.db import repo


@dataclass(frozen=True)
class Caller:
    code: str
    label: str


async def require_access(x_access_code: str | None = Header(default=None)) -> Caller:
    code = (x_access_code or "").strip()
    if not code:
        raise ApiError("unauthorized")
    label = await repo.get_active_code_label(code)
    if label is None:
        raise ApiError("unauthorized")
    return Caller(code=code, label=label)


# Para usar en las rutas: `caller: CallerDep`.
CallerDep = Annotated[Caller, Depends(require_access)]
