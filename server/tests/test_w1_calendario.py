"""«Agregar a mi calendario»: el .ics con las citas movidas (GET /v1/tasks/{id}/result.ics).

Cubre lo que se puede romper: formato RFC 5545 (CRLF, plegado sin partir acentos,
escapes), fechas en UTC, un evento solo por persona movida, el 404 sin citas
movidas y que otro código no pueda bajar el archivo.
"""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from app.core.calendar_ics import CalendarEvent, build_calendar, escape, fold, utc_stamp
from tests.conftest import OTHER_CODE
from tests.test_flow import H, _approve, _ended, _fn, _person, _ready

GDL = ZoneInfo("America/Mexico_City")


def _unfold(text: str) -> list[str]:
    return text.replace("\r\n ", "").split("\r\n")


def test_jueves_4_pm_en_guadalajara_sale_en_utc():
    assert utc_stamp(datetime(2026, 12, 17, 16, 0, tzinfo=GDL)) == "20261217T220000Z"


def test_escapes():
    assert escape("a\\b;c,d\ne") == "a\\\\b\\;c\\,d\\ne"


def test_plegado_sin_partir_acentos():
    line = "DESCRIPTION:" + "Teléfono, ñandú; acción. " * 10
    folded = fold(line)
    pieces = folded.split("\r\n")
    assert len(pieces) > 1
    assert all(len(p.encode("utf-8")) <= 75 for p in pieces)
    assert all(p.startswith(" ") for p in pieces[1:])
    assert "".join([pieces[0], *(p[1:] for p in pieces[1:])]) == line


def test_calendario_completo():
    start = datetime(2026, 12, 17, 16, 0, tzinfo=GDL)
    event = CalendarEvent(
        uid="abc@ronda",
        starts_at=start,
        ends_at=start.replace(minute=30),
        summary="Cita: Ana López",
        description="Movida desde el sábado 12 de diciembre, 10:00 am. Tel. 33 1234 5678.",
    )
    text = build_calendar("Consultorio, Dra. Ruiz", [event], datetime(2026, 12, 12, tzinfo=UTC))
    assert text.endswith("END:VCALENDAR\r\n")
    assert "\n" not in text.replace("\r\n", "")
    lines = _unfold(text)
    for expected in [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Ronda//ES", "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH", "X-WR-CALNAME:Consultorio\\, Dra. Ruiz", "UID:abc@ronda",
        "DTSTAMP:20261212T000000Z", "DTSTART:20261217T220000Z", "DTEND:20261217T223000Z",
        "SUMMARY:Cita: Ana López",
        "DESCRIPTION:Movida desde el sábado 12 de diciembre\\, 10:00 am. Tel. 33 1234 5678.",
    ]:  # fmt: skip
        assert expected in lines


async def test_ics_de_una_ronda_con_una_cita_movida(client, started_app):
    voice = started_app.state.voice
    before = len(voice.started)
    task = await _approve(client, await _ready(client, 2))
    a, b = (c["call_id"] for c in voice.started[before:])

    # Sin citas movidas todavía: 404.
    r = await client.get(f"/v1/tasks/{task['id']}/result.ics", headers=H)
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"

    offered = (await _fn(client, "get_available_slots", a, {})).json()["slots"]
    await _fn(client, "hold_slot", a, {"slot_code": offered[0]["code"]})
    await _fn(client, "confirm_slot", a, {"slot_code": offered[0]["code"]})
    await _fn(client, "record_outcome", b, {"outcome": "confirmed", "note": "Sí va"})
    await _ended(client, a, "agent_hangup")
    await _ended(client, b, "agent_hangup")

    view = (await client.get(f"/v1/tasks/{task['id']}", headers=H)).json()
    moved = _person(view, "Persona 0")
    slot = next(s for s in view["slots"] if s["code"] == offered[0]["code"])

    r = await client.get(f"/v1/tasks/{task['id']}/result.ics", headers={**H, "Origin": "null"})
    assert r.status_code == 200
    assert r.headers["content-type"] == "text/calendar; charset=utf-8"
    assert r.headers["content-disposition"] == 'attachment; filename="citas-movidas.ics"'
    assert r.headers["access-control-allow-origin"] == "*"  # mismo CORS que result.csv
    lines = _unfold(r.text)
    assert lines.count("BEGIN:VEVENT") == 1  # Persona 1 solo confirmó: no lleva evento
    assert f"UID:{moved['id']}@ronda" in lines
    assert "SUMMARY:Cita: Persona 0" in lines
    start = datetime.fromisoformat(slot["starts_at"])
    assert f"DTSTART:{utc_stamp(start)}" in lines
    assert "X-WR-CALNAME:Consultorio de la Dra. Ana Ruiz" in lines
    description = next(x for x in lines if x.startswith("DESCRIPTION:"))
    assert f"Tel. {moved['phone_display']}." in description
    assert description.endswith("Agendada por Ronda.")

    # Otro código no ve el encargo.
    r = await client.get(
        f"/v1/tasks/{task['id']}/result.ics", headers={"X-Access-Code": OTHER_CODE}
    )
    assert r.status_code == 404
