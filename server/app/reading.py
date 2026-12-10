"""Corre el lector de fondo al crear un encargo y guarda la lista lista para revisar.

Une las piezas: prepara el archivo (`reader/files.py`), llama al lector (interfaz
`Reader`), revisa teléfonos y problemas (`core/review.py`), expande los horarios
(`core/slots.py`) y lo guarda todo (`db/repo.py`). El archivo se descarta al final.
"""

import logging
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from app.config import Settings
from app.core import messages
from app.core.phones import normalize
from app.core.review import PersonInput, review_people
from app.core.slots import expand_ranges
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


async def review(people: list[PersonInput], settings: Settings):
    """Revisa la lista con el modo seguro y la lista de «no llamar» de la base."""
    numbers = [e164 for e164 in (normalize(p.phone) for p in people) if e164]
    return review_people(
        people,
        safe_mode=settings.demo_safe_mode,
        safe_numbers=settings.safe_numbers,
        do_not_call=await repo.do_not_call_among(numbers),
    )
