"""Lector y voz falsos para probar el flujo completo sin llaves ni llamadas reales.

`FakeReader` lee el CSV de ejemplo como lo haría el lector real. `FakeVoice` usa la
verificación de firma real de Retell (con una llave de prueba) pero no llama a nadie.
"""

import csv
import io
import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from retell.lib.webhook_auth import symmetric

from app.core.models import CallEvent, PreparedFile, ReadPerson, ReadResult
from app.voice.base import VoiceBusy
from app.voice.retell import RetellVoice

VOICE_KEY = "llave-de-prueba-de-voz"


class FakeReader:
    """Toma el CSV (Nombre, Teléfono, Hora, Motivo) con citas de hoy y ofrece jue y vie."""

    async def read(
        self, *, business_name, instructions_text, file: PreparedFile | None, today: date, tz
    ):
        zone = ZoneInfo(tz)
        people = []
        for row in csv.DictReader(io.StringIO(file.text if file else "")):
            hour, minute = (int(x) for x in row["Hora"].split(":"))
            at = datetime(today.year, today.month, today.day, hour, minute, tzinfo=zone)
            people.append(ReadPerson(row["Nombre"], row["Teléfono"], at, row["Motivo"]))
        thursday = today + timedelta(days=(3 - today.weekday()) % 7 or 7)
        ranges = []
        for day in (thursday, thursday + timedelta(days=1)):
            start = datetime(day.year, day.month, day.day, 16, tzinfo=zone)
            ranges.append((start, start + timedelta(hours=3)))
        return ReadResult(
            kind="reschedule",
            goal_summary="Mover las citas de hoy al jueves o viernes en la tarde",
            agent_instructions="Explica que la doctora no viene hoy y ofrece otro horario.",
            slot_minutes=30,
            free_ranges=ranges,
            people=people,
            notes=[],
        )


class FakeVoice(RetellVoice):
    def __init__(self):
        super().__init__(api_key=VOICE_KEY, from_number="+523300000000")
        self.started: list[dict] = []
        self.busy = False
        self.finished_calls: dict[str, CallEvent] = {}

    async def start_call(self, *, to_number, variables, metadata) -> str:
        if self.busy:
            raise VoiceBusy("sin lugar")
        call_id = f"call_{len(self.started) + 1}"
        self.started.append({"call_id": call_id, "to": to_number, **variables, **metadata})
        return call_id

    async def get_call(self, call_id: str) -> CallEvent:
        return self.finished_calls[call_id]


def signed(payload: dict, key: str = VOICE_KEY) -> tuple[bytes, dict]:
    """Cuerpo y encabezados firmados como los manda Retell."""
    body = json.dumps(payload)
    return body.encode(), {
        "content-type": "application/json",
        "x-retell-signature": symmetric["sign"](body, key),
    }
