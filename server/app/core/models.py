"""Tipos neutros que cruzan entre capas, sin depender de Retell ni de Anthropic.

`voice/` traduce lo de Retell a `CallEvent` y `FunctionCall`; `reader/` regresa un
`ReadResult`. Así el resto del servidor no sabe qué proveedor hay detrás.
"""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class CallEvent:
    """Un aviso sobre una llamada (webhook o consulta al proveedor)."""

    kind: str  # "started", "ended", "analyzed" u "other"
    call_id: str
    raw_kind: str = ""
    ended_reason: str | None = None
    duration_s: int | None = None
    recording_url: str | None = None
    summary: str | None = None
    in_voicemail: bool = False
    is_finished: bool = False  # para el barrido: la llamada ya no sigue
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class FunctionCall:
    """Una función que el agente pidió a mitad de la llamada."""

    name: str
    call_id: str
    args: dict


@dataclass(frozen=True)
class ReadPerson:
    name: str
    phone: str
    original_at: datetime | None
    note: str


@dataclass(frozen=True)
class ReadResult:
    """Lo que sacó el lector de la foto o archivo y del encargo."""

    kind: str
    goal_summary: str
    agent_instructions: str
    slot_minutes: int
    free_ranges: list[tuple[datetime, datetime]]
    people: list[ReadPerson]
    notes: list[str]


@dataclass(frozen=True)
class PreparedFile:
    """El archivo listo para el lector: una imagen JPG o texto (CSV)."""

    file_name: str
    image_jpeg: bytes | None = None
    text: str | None = None
