"""Despachador: aprueba encargos, lanza llamadas respetando topes y cierra resultados.

No es un proceso aparte: se llama al aprobar, al terminar cada llamada (webhook) y
desde el barrido. Toma a la siguiente persona con una consulta atómica, así que
nunca llama dos veces a la misma. Solo conoce la interfaz de voz, no a Retell.
Ver docs/21-llamadas-retell.md («Despachador», «Barrido»).
"""

import asyncio
import logging
import time
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from app.config import Settings
from app.core import limits, messages, outcomes, slots
from app.core.models import CallEvent
from app.db import repo
from app.voice.base import VoiceBusy, VoiceError, VoiceProvider

log = logging.getLogger("ronda.dispatcher")

STALE_CALL_SECONDS = 6 * 60
# Cada persona se marca una vez; si Retell no tenía línea, se reintenta una sola vez más.
MAX_ATTEMPTS_PER_PERSON = 2
SWEEP_SECONDS = 20
PURGE_DAYS = 7

# Una sola réplica: un candado basta para no pasar el límite de simultáneas.
_dispatch_lock = asyncio.Lock()
_last_purge = 0.0


class Rejected(Exception):
    """No se puede aprobar. `code` es un código de error de la API."""

    def __init__(self, code: str, message: str | None = None):
        super().__init__(code)
        self.code = code
        self.message = message


def _now() -> datetime:
    return datetime.now(ZoneInfo("UTC"))


# ---------- Aprobar ----------


async def approve(
    task: dict, confirm_count: int, settings: Settings, voice: VoiceProvider | None
) -> None:
    if task["status"] != "review":
        raise Rejected("invalid_state")
    counts = await repo.count_people_by_status(task["id"])
    callable_count = counts.get("queued", 0)
    if callable_count == 0:
        raise Rejected("validation", messages.APPROVE_NOBODY)
    if confirm_count != callable_count:
        raise Rejected("validation", messages.APPROVE_COUNT_MISMATCH.format(n=callable_count))
    now = _now()
    if not limits.within_calling_hours(now, settings.calling_window, settings.business_tz):
        hours = settings.calling_hours.replace("-", "–")
        raise Rejected("outside_hours", messages.ERRORS["outside_hours"].format(hours=hours))
    since = limits.day_start(now, settings.business_tz)
    error = limits.approve_error(
        tasks_today=await repo.count_tasks_approved_since(task["access_code"], since),
        max_tasks=settings.max_tasks_per_code_per_day,
        calls_today=await repo.count_calls_since(since),
        new_calls=callable_count,
        max_calls=settings.max_calls_per_day,
    )
    if error == "tasks_per_day":
        max_tasks = settings.max_tasks_per_code_per_day
        raise Rejected("limit_reached", messages.LIMIT_TASKS_PER_DAY.format(max=max_tasks))
    if error == "calls_per_day":
        raise Rejected("limit_reached", messages.LIMIT_CALLS_PER_DAY)
    if not await repo.start_calling(task["id"], callable_count):
        raise Rejected("invalid_state")
    await dispatch(task["id"], settings, voice)


# ---------- Lanzar llamadas ----------


async def dispatch(task_id: UUID, settings: Settings, voice: VoiceProvider | None) -> None:
    """Lanza llamadas hasta llenar los lugares libres del encargo y del servidor."""
    async with _dispatch_lock:
        while await _launch_next(task_id, settings, voice):
            pass
    await finish_if_done(task_id)


async def _launch_next(task_id: UUID, settings: Settings, voice: VoiceProvider | None) -> bool:
    """Intenta una llamada. Regresa True si conviene intentar otra enseguida."""
    now = _now()
    if not limits.within_calling_hours(now, settings.calling_window, settings.business_tz):
        return False
    if not limits.can_start_call(
        calling_task=await repo.count_calling(task_id),
        max_task=settings.max_concurrent_calls,
        calling_all=await repo.count_calling(),
        max_all=settings.max_concurrent_calls_global,
    ):
        return False
    person = await repo.take_next_queued(task_id)
    if person is None:
        return False

    since = limits.day_start(now, settings.business_tz)
    if await repo.count_calls_since(since) > settings.max_calls_per_day:
        await close_person(person, "failed", messages.LIMIT_CALLS_PER_DAY)
        return True
    dnc = await repo.do_not_call_among([person["phone_e164"]])
    reason = limits.blocked_reason(
        person["phone_e164"],
        safe_mode=settings.demo_safe_mode,
        safe_numbers=settings.safe_numbers,
        do_not_call=dnc,
    )
    if reason:
        note = messages.EXCLUDED_DO_NOT_CALL if reason == "do_not_call" else ""
        await repo.exclude_person(person["id"], note)
        return True
    if voice is None:
        await close_person(person, "failed", messages.VOICE_NOT_CONFIGURED)
        return True

    task = await repo.get_task(task_id)
    try:
        call_id = await voice.start_call(
            to_number=person["phone_e164"],
            variables=call_variables(task, person, settings, now),
            metadata={"task_id": str(task_id), "person_id": str(person["id"])},
        )
    except VoiceBusy:
        if await repo.requeue_once(person["id"]):
            return False  # se espera a que termine otra llamada
        await close_person(person, "failed", messages.VOICE_BUSY)
        return True
    except VoiceError as exc:
        log.warning("No se pudo crear la llamada de %s: %s", person["id"], exc)
        await close_person(person, "failed", messages.VOICE_CALL_FAILED)
        return True
    await repo.set_call_id(person["id"], call_id)
    await repo.add_event(task_id, "call_started", messages.EV_CALLING, person["id"])
    return True


def call_variables(task: dict, person: dict, settings: Settings, now: datetime) -> dict[str, str]:
    """Variables dinámicas del agente de voz (solo texto). Ver docs/21-llamadas-retell.md."""
    tz = settings.business_tz
    original = person["original_at"]
    original_label = slots.moment_label(original, tz, now) if original else ""
    return {
        "business_name": task["business_name"],
        "person_name": person["name"],
        "original_label": original_label,
        "kind": task["kind"],
        "goal_summary": task["goal_summary"],
        "agent_instructions": task["agent_instructions"],
        "today_label": slots.today_label(now, tz),
        "voicemail_message": messages.voicemail_message(
            task["kind"], task["business_name"], person["name"], original_label
        ),
    }


# ---------- Cerrar personas y encargos ----------


async def close_person(person: dict, status: str, note: str = "") -> bool:
    """Estado final una sola vez, con su evento. Regresa False si ya tenía resultado."""
    closed = await repo.close_person(person["id"], status, note)
    if closed is None:
        return False
    await repo.release_holds(person["id"])
    if status == "do_not_call":
        await repo.add_do_not_call(person["phone_e164"])
    text = messages.ev_outcome(status, note=note)
    await repo.add_event(person["task_id"], outcomes.event_kind(status), text, person["id"])
    return True


async def finish_if_done(task_id: UUID) -> None:
    if await repo.finish_task_if_done(task_id):
        counts = await repo.count_people_by_status(task_id)
        summary = messages.summary_line(counts)
        await repo.add_event(task_id, "task_done", messages.ev_task_done(summary))


async def call_finished(
    person: dict, event: CallEvent, settings: Settings, voice: VoiceProvider | None
) -> None:
    """La llamada terminó: guardar datos, cerrar si el agente no lo hizo, seguir llamando."""
    await repo.save_call_details(
        person["id"],
        ended_reason=event.ended_reason,
        duration_s=event.duration_s,
        recording_url=event.recording_url,
        summary=event.summary,
    )
    await repo.release_holds(person["id"])
    current = await repo.get_person(person["id"])
    if current and current["status"] == "calling":
        status = outcomes.status_from_end(event.ended_reason, event.in_voicemail)
        if status == outcomes.REQUEUE:
            if not await repo.requeue_once(person["id"]):
                await close_person(current, "failed", messages.VOICE_BUSY)
        else:
            note = (event.summary or "") if status == "other" else ""
            await close_person(current, status, note)
    await dispatch(person["task_id"], settings, voice)


# ---------- Barrido ----------


async def sweep_once(settings: Settings, voice: VoiceProvider | None) -> None:
    """Libera apartados vencidos, reconcilia llamadas atoradas y reanuda encargos."""
    global _last_purge
    await repo.release_expired_holds()
    for person in await repo.stale_calls(STALE_CALL_SECONDS):
        await _reconcile(person, settings, voice)
    for task_id in await repo.task_ids_calling():
        await dispatch(task_id, settings, voice)
    if time.monotonic() - _last_purge > 24 * 3600:
        _last_purge = time.monotonic()
        removed = await repo.purge_old_tasks(PURGE_DAYS)
        if removed:
            log.info("Se borraron %s encargos de más de %s días", removed, PURGE_DAYS)


async def _reconcile(person: dict, settings: Settings, voice: VoiceProvider | None) -> None:
    if not person["call_id"] or voice is None:
        await close_person(person, "failed", messages.VOICE_CALL_FAILED)
        await finish_if_done(person["task_id"])
        return
    try:
        event = await voice.get_call(person["call_id"])
    except VoiceError:
        return  # se intenta en el siguiente barrido
    if event.is_finished:
        await call_finished(person, event, settings, voice)


async def sweep_forever(settings: Settings, get_voice) -> None:
    while True:
        try:
            await sweep_once(settings, get_voice())
        except Exception:
            log.exception("Falló el barrido")
        await asyncio.sleep(SWEEP_SECONDS)
