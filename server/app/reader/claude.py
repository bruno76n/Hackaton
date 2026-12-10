"""Lector con la API de Anthropic: una sola llamada con el encargo y la foto o el archivo.

Usa salida estructurada (JSON outputs con `messages.parse` y un modelo Pydantic),
que es lo que recomienda la documentación oficial para Claude Sonnet 5.5: ese modelo
no acepta forzar una herramienta con `tool_choice`. La llave es
RONDA_ANTHROPIC_API_KEY y se pasa explícita, para no chocar con la de Claude Code.
"""

import asyncio
import base64
from datetime import date, datetime
from typing import Literal
from zoneinfo import ZoneInfo

import anthropic
from pydantic import BaseModel, Field

from app.core.models import PreparedFile, ReadPerson, ReadResult
from app.core.slots import WEEKDAYS
from app.reader.base import ReaderError

TIMEOUT_SECONDS = 60

# Instrucciones del lector (un solo lugar). Ver docs/20-lector.md.
SYSTEM_PROMPT = """\
Eres el lector de Ronda. Un negocio te da una lista de personas (foto de una agenda o
libreta, Excel o CSV) y un encargo escrito en palabras normales. Tu trabajo es sacar
la lista exacta y preparar la ronda de llamadas que hará un asistente de voz.

Reglas:
- Copia los teléfonos exactamente como se ven. No completes dígitos que no se ven.
  Si un dato no se lee, déjalo vacío y anótalo en "notes".
- No inventes personas. Si una fila está tachada, no la incluyas y anótalo en "notes".
- Resuelve fechas relativas («hoy», «mañana», «el jueves») con la fecha de hoy y la
  zona horaria que se te dan. Si la cita no trae fecha pero el encargo habla de
  «hoy», usa hoy. Escribe fechas en ISO 8601 con desfase horario, por ejemplo
  2026-12-17T16:00:00-06:00. Si no hay cita, deja "original_at" vacío.
- "kind": confirm (confirmar citas), reschedule (mover citas), notify (dar un aviso) u
  other.
- "free_ranges" solo si el encargo da horarios para mover. Si dice «en la tarde» sin
  horas, usa de 16:00 a 19:00 y anótalo en "notes". Si dice «jueves o viernes», da un
  rango por cada día. Nunca uses días ya pasados.
- "slot_minutes": la duración de cada cita si el encargo la dice; si no, 30.
- "goal_summary": una frase corta para la persona que usa Ronda, en español de
  México: qué se va a lograr.
- "agent_instructions": instrucciones para el asistente de voz, en segunda persona y
  en español de México: qué decir, qué ofrecer y qué no prometer. Nunca incluyas
  datos de una persona en particular; son para todas.
- "notes": dudas o datos que no se leyeron bien, en frases cortas en español, para
  que la persona las revise. Si no hay, una lista vacía.
"""


class _FreeRange(BaseModel):
    from_: str = Field(alias="from", description="Inicio, ISO 8601 con desfase")
    to: str = Field(description="Fin, ISO 8601 con desfase")


class _Person(BaseModel):
    name: str
    phone: str = Field(description="Tal como se ve; vacío si no hay")
    original_at: str = Field(description="Cita original, ISO 8601 con desfase; vacío si no hay")
    note: str = Field(description="Motivo u otro dato de la fila; vacío si no hay")


class _TaskOutput(BaseModel):
    kind: Literal["confirm", "reschedule", "notify", "other"]
    goal_summary: str
    agent_instructions: str
    slot_minutes: int
    free_ranges: list[_FreeRange]
    people: list[_Person]
    notes: list[str]


class ClaudeReader:
    def __init__(self, api_key: str, model: str):
        self._client = anthropic.AsyncAnthropic(
            api_key=api_key, timeout=TIMEOUT_SECONDS, max_retries=0
        )
        self._model = model

    async def read(
        self,
        *,
        business_name: str,
        instructions_text: str,
        file: PreparedFile | None,
        today: date,
        tz: str,
    ) -> ReadResult:
        content = _user_content(business_name, instructions_text, file, today, tz)
        output = await self._call_with_one_retry(content)
        return _to_result(output, tz)

    async def _call_with_one_retry(self, content: list[dict]) -> _TaskOutput:
        last_error: Exception | None = None
        for _ in range(2):
            try:
                response = await asyncio.wait_for(
                    self._client.messages.parse(
                        model=self._model,
                        max_tokens=8000,
                        system=SYSTEM_PROMPT,
                        messages=[{"role": "user", "content": content}],
                        output_format=_TaskOutput,
                    ),
                    timeout=TIMEOUT_SECONDS,
                )
                if response.parsed_output is not None:
                    return response.parsed_output
                last_error = ReaderError(f"Sin salida estructurada ({response.stop_reason})")
            except (anthropic.APIError, TimeoutError, ValueError) as exc:
                last_error = exc
        raise ReaderError(str(last_error))


def _user_content(
    business_name: str, instructions_text: str, file: PreparedFile | None, today: date, tz: str
) -> list[dict]:
    weekday = WEEKDAYS[today.weekday()]
    header = (
        f"Negocio que llama: {business_name or 'sin nombre'}\n"
        f"Hoy es {weekday} {today.isoformat()}. Zona horaria: {tz}.\n\n"
        f"Encargo:\n{instructions_text}\n"
    )
    blocks: list[dict] = []
    if file and file.image_jpeg:
        data = base64.standard_b64encode(file.image_jpeg).decode()
        blocks.append(
            {
                "type": "image",
                "source": {"type": "base64", "media_type": "image/jpeg", "data": data},
            }
        )
        header += "\nLa lista está en la imagen."
    elif file and file.text:
        header += f"\nLa lista viene del archivo «{file.file_name}» (CSV):\n\n{file.text}"
    else:
        header += "\nNo hay archivo: la lista, si la hay, viene en el encargo."
    blocks.append({"type": "text", "text": header})
    return blocks


def _to_result(output: _TaskOutput, tz: str) -> ReadResult:
    notes = list(output.notes)
    ranges = []
    for item in output.free_ranges:
        start, end = _parse_moment(item.from_, tz), _parse_moment(item.to, tz)
        if start and end and end > start:
            ranges.append((start, end))
        else:
            notes.append(f"No entendí el horario libre {item.from_} – {item.to}.")
    people = [
        ReadPerson(
            name=p.name.strip(),
            phone=p.phone.strip(),
            original_at=_parse_moment(p.original_at, tz),
            note=p.note.strip(),
        )
        for p in output.people
        if p.name.strip() or p.phone.strip()
    ]
    return ReadResult(
        kind=output.kind,
        goal_summary=output.goal_summary.strip(),
        agent_instructions=output.agent_instructions.strip(),
        slot_minutes=output.slot_minutes if 5 <= output.slot_minutes <= 240 else 30,
        free_ranges=ranges,
        people=people,
        notes=notes,
    )


def _parse_moment(value: str, tz: str) -> datetime | None:
    """ISO 8601; si viene sin zona, se toma la del negocio."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=ZoneInfo(tz))
    return moment
