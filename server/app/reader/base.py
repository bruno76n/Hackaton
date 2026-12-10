"""Interfaz del lector: de un archivo y un encargo en palabras a una lista revisable.

Hoy la implementación es Claude (`reader/claude.py`); el resto del servidor solo
conoce esta interfaz y los tipos neutros de `core/models.py`.
"""

from datetime import date
from typing import Protocol

from app.core.models import PreparedFile, ReadResult


class ReaderError(Exception):
    """El lector no pudo producir una lista (el modelo falló o tardó demasiado)."""


class Reader(Protocol):
    async def read(
        self,
        *,
        business_name: str,
        instructions_text: str,
        file: PreparedFile | None,
        today: date,
        tz: str,
    ) -> ReadResult: ...
