"""Archivo de calendario (.ics, RFC 5545) con las citas que Ronda movió.

Python puro y sin dependencias: recibe los eventos ya armados y regresa el texto
del calendario. Lo usa `GET /v1/tasks/{id}/result.ics` (docs/12-api.md) para que
quien pidió la ronda agregue las citas nuevas a su calendario con un clic.
"""

from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(frozen=True)
class CalendarEvent:
    uid: str
    starts_at: datetime  # con zona
    ends_at: datetime  # con zona
    summary: str
    description: str


def build_calendar(name: str, events: list[CalendarEvent], now: datetime) -> str:
    """El calendario completo: líneas plegadas y terminadas en CRLF."""
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Ronda//ES",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{escape(name)}",
    ]
    for event in events:
        lines += [
            "BEGIN:VEVENT",
            f"UID:{escape(event.uid)}",
            f"DTSTAMP:{utc_stamp(now)}",
            f"DTSTART:{utc_stamp(event.starts_at)}",
            f"DTEND:{utc_stamp(event.ends_at)}",
            f"SUMMARY:{escape(event.summary)}",
            f"DESCRIPTION:{escape(event.description)}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "".join(fold(line) + "\r\n" for line in lines)


def utc_stamp(moment: datetime) -> str:
    """Fecha y hora en UTC con la forma de RFC 5545: 20261217T220000Z."""
    return moment.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def escape(text: str) -> str:
    """Escapa un valor de texto: diagonal invertida, punto y coma, coma y saltos de línea."""
    text = text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return text.replace("\r\n", "\\n").replace("\r", "\\n").replace("\n", "\\n")


def fold(line: str) -> str:
    """Parte una línea en tramos de 75 octetos como máximo sin partir un carácter UTF-8.

    Cada tramo después del primero empieza con un espacio, que cuenta en sus 75.
    """
    parts: list[str] = []
    current, size = "", 0
    for char in line:
        width = len(char.encode("utf-8"))
        if size + width > 75:
            parts.append(current)
            current, size = " ", 1
        current += char
        size += width
    parts.append(current)
    return "\r\n".join(parts)
