"""Horarios: expandir rangos libres, etiquetas en español e interpretar preferencias.

Python puro. El agente de voz y el panel nunca formatean fechas: todo sale de aquí
ya en español de México («jueves 17, 5:00 pm», «hoy 10:00 am»). Las reglas de
apartar y confirmar viven en la base (db/repo.py); ver docs/22-horarios.md.
"""

import re
import unicodedata
from collections.abc import Callable, Iterable
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

WEEKDAYS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MONTHS = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]  # fmt: skip
_NUMBER_WORDS = {
    "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6,
    "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12,
}  # fmt: skip


# ---------- Expandir rangos ----------


def in_zone(moment: datetime | None, tz: str) -> datetime | None:
    """Una hora sin zona se toma en la zona del negocio; con zona, se deja igual."""
    if moment is not None and moment.tzinfo is None:
        return moment.replace(tzinfo=ZoneInfo(tz))
    return moment


def expand_ranges(
    ranges: Iterable[tuple[datetime, datetime]], minutes: int, max_slots: int
) -> tuple[list[tuple[datetime, datetime]], bool]:
    """Parte cada rango en horarios de `minutes`. Regresa (horarios, ¿se cortó?).

    Solo entra un horario si cabe completo en el rango. Sin repetidos, en orden.
    """
    step = timedelta(minutes=max(5, minutes))
    starts: set[datetime] = set()
    for start, end in ranges:
        current = start
        while current + step <= end:
            starts.add(current)
            current += step
    ordered = sorted(starts)
    truncated = len(ordered) > max_slots
    return [(s, s + step) for s in ordered[:max_slots]], truncated


def slot_codes(count: int) -> list[str]:
    """Códigos cortos por encargo para que el agente no repita ids largos."""
    return [f"h{i}" for i in range(1, count + 1)]


# ---------- Etiquetas en español ----------


def time_label(moment: datetime) -> str:
    """«5:00 pm», «10:30 am», «12:00 pm»."""
    hour = moment.hour % 12 or 12
    suffix = "am" if moment.hour < 12 else "pm"
    return f"{hour}:{moment.minute:02d} {suffix}"


def day_label(day: date, today: date) -> str:
    """«hoy», «mañana», «jueves 17» o, en otro mes, «jueves 7 de enero»."""
    if day == today:
        return "hoy"
    if day == today + timedelta(days=1):
        return "mañana"
    base = f"{WEEKDAYS[day.weekday()]} {day.day}"
    if day.month != today.month or abs((day - today).days) > 27:
        base += f" de {MONTHS[day.month - 1]}"
    return base


def short_day_label(moment: datetime, tz: str) -> str:
    """«Jue 17», «Mié 16»: el día de un horario para el tablero."""
    local = moment.astimezone(ZoneInfo(tz))
    return f"{WEEKDAYS[local.weekday()][:3].capitalize()} {local.day}"


def hours_label(start: time, end: time) -> str:
    """(09:00, 20:00) → «9:00 am a 8:00 pm»."""
    today = date.today()
    first, last = datetime.combine(today, start), datetime.combine(today, end)
    return f"{time_label(first)} a {time_label(last)}"


def moment_label(moment: datetime, tz: str, now: datetime) -> str:
    """«hoy 10:00 am», «mañana 9:30 am», «jueves 17, 5:00 pm»."""
    zone = ZoneInfo(tz)
    local = moment.astimezone(zone)
    today = now.astimezone(zone).date()
    day = day_label(local.date(), today)
    separator = " " if day in ("hoy", "mañana") else ", "
    return f"{day}{separator}{time_label(local)}"


def today_label(now: datetime, tz: str) -> str:
    """«jueves 10 de diciembre» (para el agente)."""
    local = now.astimezone(ZoneInfo(tz))
    return f"{WEEKDAYS[local.weekday()]} {local.day} de {MONTHS[local.month - 1]}"


# ---------- Preferencias («el viernes», «temprano», «a las cinco») ----------


def _plain(text: str) -> str:
    """Minúsculas y sin acentos, para comparar."""
    folded = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in folded if unicodedata.category(c) != "Mn")


def preference_filter(preference: str, now: datetime, tz: str) -> Callable[[datetime], bool] | None:
    """Convierte una preferencia en palabras a un filtro sobre la hora local.

    Regresa None si no se entendió nada (entonces no se filtra). Reglas simples:
    días de la semana, «hoy», «mañana», número de día, «temprano»/«en la mañana»
    (antes de 12), «tarde» (12 a 19), «noche» (19 en adelante) y «a las N».
    """
    text = _plain(preference or "")
    if not text.strip():
        return None
    zone = ZoneInfo(tz)
    today = now.astimezone(zone).date()
    day_checks: list[Callable[[date], bool]] = []
    hour_checks: list[Callable[[int, int], bool]] = []

    morning = bool(re.search(r"\b(en|por|de) la manana\b", text)) or "temprano" in text
    text_wo_morning = re.sub(r"\b(en|por|de) la manana\b", " ", text)

    for index, name in enumerate(WEEKDAYS):
        if re.search(rf"\b{_plain(name)}\b", text):
            day_checks.append(lambda d, i=index: d.weekday() == i)
    if re.search(r"\bpasado manana\b", text_wo_morning):
        day_checks.append(lambda d: d == today + timedelta(days=2))
    elif re.search(r"\bmanana\b", text_wo_morning):
        day_checks.append(lambda d: d == today + timedelta(days=1))
    if re.search(r"\bhoy\b", text):
        day_checks.append(lambda d: d == today)
    for match in re.finditer(r"\b(?:el|dia)\s+(\d{1,2})\b", text):
        number = int(match.group(1))
        day_checks.append(lambda d, n=number: d.day == n)

    if morning:
        hour_checks.append(lambda h, m: h < 12)
    if re.search(r"\btarde\b", text):
        hour_checks.append(lambda h, m: 12 <= h < 19)
    if re.search(r"\bnoche\b", text):
        hour_checks.append(lambda h, m: h >= 19)
    hour_match = re.search(r"\blas?\s+(\d{1,2}|" + "|".join(_NUMBER_WORDS) + r")\b", text)
    if hour_match:
        raw = hour_match.group(1)
        hour = int(raw) if raw.isdigit() else _NUMBER_WORDS[raw]
        if 1 <= hour <= 23:
            hour_checks.append(lambda h, m, x=hour: h in (x, x + 12))

    if not day_checks and not hour_checks:
        return None

    def matches(moment: datetime) -> bool:
        local = moment.astimezone(zone)
        day_ok = not day_checks or any(check(local.date()) for check in day_checks)
        hour_ok = not hour_checks or all(check(local.hour, local.minute) for check in hour_checks)
        return day_ok and hour_ok

    return matches
