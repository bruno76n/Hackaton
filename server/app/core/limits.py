"""Reglas del demo antes de llamar: modo seguro, «no llamar», horario y topes. Python puro.

Ronda hace llamadas reales que cuestan y llegan a personas reales; estas reglas se
revisan al aprobar y otra vez antes de cada llamada. Ver docs/50-seguridad-y-limites.md.
"""

from datetime import datetime, time
from zoneinfo import ZoneInfo


def within_calling_hours(now: datetime, window: tuple[time, time], tz: str) -> bool:
    """¿Es horario de llamadas en la zona del negocio? Inicio incluido, fin excluido."""
    local = now.astimezone(ZoneInfo(tz)).time()
    start, end = window
    if start <= end:
        return start <= local < end
    return local >= start or local < end  # ventana que cruza la medianoche


def day_start(now: datetime, tz: str) -> datetime:
    """Inicio del día de hoy en la zona del negocio (para contar topes diarios)."""
    local = now.astimezone(ZoneInfo(tz))
    return local.replace(hour=0, minute=0, second=0, microsecond=0)


def blocked_reason(
    phone_e164: str, *, safe_mode: bool, safe_numbers: set[str], do_not_call: set[str]
) -> str | None:
    """Motivo para no llamar a un número, o None si se puede."""
    if not phone_e164:
        return "invalid_phone"
    if phone_e164 in do_not_call:
        return "do_not_call"
    if safe_mode and phone_e164 not in safe_numbers:
        return "not_allowed_in_safe_mode"
    return None


def approve_error(
    *,
    tasks_today: int,
    max_tasks: int,
    calls_today: int,
    new_calls: int,
    max_calls: int,
) -> str | None:
    """`limit_reached` si aprobar pasaría un tope diario; None si se puede."""
    if tasks_today >= max_tasks:
        return "tasks_per_day"
    if calls_today + new_calls > max_calls:
        return "calls_per_day"
    return None


def can_start_call(*, calling_task: int, max_task: int, calling_all: int, max_all: int) -> bool:
    """¿Hay lugar para otra llamada en este encargo y en todo el servidor?"""
    return calling_task < max_task and calling_all < max_all
