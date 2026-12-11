"""Lleva un encargo de la lista a «por revisar»: leyéndola o recibiéndola ya leída.

Une las piezas: prepara el archivo (`reader/files.py`), llama al lector (interfaz
`Reader`), revisa teléfonos y problemas (`core/review.py`), expande los horarios
(`core/slots.py`) y lo guarda todo (`db/repo.py`). El archivo se descarta al final.
El panel usa `read_task` (de fondo, con foto o archivo); el MCP usa
`create_from_list`, porque el agente ya leyó la lista por su cuenta.
"""

import logging
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from app.config import Settings
from app.core import messages
from app.core.models import ReadPerson, ReadResult
from app.core.phones import normalize
from app.core.review import PersonInput, review_people
from app.core.slots import expand_ranges, in_zone
from app.db import repo
from app.reader.base import Reader
from app.reader.files import FileUnreadable, prepare

log = logging.getLogger("ronda.reading")


async def read_task(
    task_id: UUID,
    *,
    reader: Reader | None,
    settings: Settings,
    business_name: str,
    request_text: str,
    file_name: str | None,
    file_data: bytes | None,
) -> None:
    try:
        prepared = prepare(file_name, file_data) if file_name and file_data else None
    except FileUnreadable:
        await repo.mark_read_failed(task_id, [messages.ERRORS["file_unreadable"]])
        return
    if reader is None:
        await repo.mark_read_failed(task_id, [messages.READER_NOT_CONFIGURED])
        return

    now = datetime.now(ZoneInfo(settings.business_tz))
    try:
        result = await reader.read(
            business_name=business_name,
            instructions_text=request_text,
            file=prepared,
            today=now.date(),
            tz=settings.business_tz,
        )
    except Exception:
        log.exception("El lector falló en el encargo %s", task_id)
        await repo.mark_read_failed(task_id, [messages.READ_FAILED_MODEL])
        return

    if not result.people:
        await repo.mark_read_failed(task_id, [messages.READ_FAILED_NO_PEOPLE, *result.notes])
        return
    await save_reading(task_id, result, settings)


async def save_reading(task_id: UUID, result: ReadResult, settings: Settings) -> None:
    """Recorta a los topes, revisa la lista, expande horarios y pasa el encargo a `review`."""
    notes = list(result.notes)
    people = result.people
    if len(people) > settings.max_people_per_task:
        notes.append(
            messages.READ_NOTE_TRUNCATED.format(total=len(people), max=settings.max_people_per_task)
        )
        people = people[: settings.max_people_per_task]

    reviewed = await review(
        [PersonInput(p.name, p.phone, p.original_at, p.note) for p in people], settings
    )
    slots, truncated = expand_ranges(
        result.free_ranges, result.slot_minutes, settings.max_slots_per_task
    )
    if truncated:
        notes.append(messages.READ_NOTE_SLOTS_TRUNCATED.format(max=settings.max_slots_per_task))

    await repo.save_read_result(
        task_id,
        kind=result.kind,
        goal_summary=result.goal_summary,
        agent_instructions=result.agent_instructions,
        slot_minutes=result.slot_minutes,
        notes=notes,
        people=reviewed,
        slots=slots,
    )


class ListNotUsable(Exception):
    """El encargo no se puede armar con lo que mandó el agente. Trae el mensaje en español."""


async def create_from_list(
    *,
    code: str,
    reader: Reader | None,
    settings: Settings,
    business_name: str,
    request_text: str,
    people: list[ReadPerson],
    free_ranges: list[tuple[datetime, datetime]] | None = None,
    slot_minutes: int | None = None,
    kind: str | None = None,
    goal_summary: str | None = None,
    agent_instructions: str | None = None,
) -> UUID:
    """Crea un encargo ya en `review` con la lista que trae un agente (MCP).

    Lo que el agente no mande (tipo, resumen, instrucciones, horarios) lo arma el
    lector con el texto del encargo, sin archivo. Las personas siempre son las del
    agente. Mismos topes, modo seguro y revisión que el panel.
    """
    if not people:
        raise ListNotUsable(messages.READ_FAILED_NO_PEOPLE)
    tz = settings.business_tz
    if not (kind and goal_summary and agent_instructions) or free_ranges is None:
        if reader is None:
            raise ListNotUsable(messages.READER_NOT_CONFIGURED)
        try:
            read = await reader.read(
                business_name=business_name,
                instructions_text=request_text,
                file=None,
                today=datetime.now(ZoneInfo(tz)).date(),
                tz=tz,
            )
        except Exception as exc:
            log.exception("El lector falló al interpretar un encargo del MCP")
            raise ListNotUsable(messages.READ_FAILED_MODEL) from exc
        kind = kind or read.kind
        goal_summary = goal_summary or read.goal_summary
        agent_instructions = agent_instructions or read.agent_instructions
        slot_minutes = slot_minutes or read.slot_minutes
        free_ranges = read.free_ranges if free_ranges is None else free_ranges
    task_id = await repo.create_task(
        code=code, source="mcp", business_name=business_name, request_text=request_text,
        file_name=None,
    )  # fmt: skip
    result = ReadResult(
        kind=kind,
        goal_summary=goal_summary,
        agent_instructions=agent_instructions,
        slot_minutes=slot_minutes or 30,
        free_ranges=[(in_zone(a, tz), in_zone(b, tz)) for a, b in free_ranges],
        people=[ReadPerson(p.name, p.phone, in_zone(p.original_at, tz), p.note) for p in people],
        notes=[],
    )
    await save_reading(task_id, result, settings)
    return task_id


async def edit_people(
    task_id: UUID, people: list[PersonInput], ids: list[UUID | None], settings: Settings
) -> None:
    """Revisa y guarda la lista editada (solo en `review`; si no, `repo.NotEditable`)."""
    await repo.replace_people(task_id, await review(people, settings), ids)


async def review(people: list[PersonInput], settings: Settings):
    """Revisa la lista con el modo seguro y la lista de «no llamar» de la base."""
    numbers = [e164 for e164 in (normalize(p.phone) for p in people) if e164]
    return review_people(
        people,
        safe_mode=settings.demo_safe_mode,
        safe_numbers=settings.safe_numbers,
        do_not_call=await repo.do_not_call_among(numbers),
    )
