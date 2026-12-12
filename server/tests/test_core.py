"""Pruebas de la lógica pura: teléfonos, horarios y etiquetas, estados y motivos de fin."""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.core import messages, outcomes, phones, slots, states

TZ = "America/Mexico_City"
Z = ZoneInfo(TZ)
NOW = datetime(2026, 12, 10, 12, 0, tzinfo=Z)  # jueves 10 de diciembre


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("33 1234 5678", "+523312345678"),
        ("33-1234-5678", "+523312345678"),
        ("(33) 1234 5678", "+523312345678"),
        ("+52 33 1234 5678", "+523312345678"),
        ("52 33 1234 5678", "+523312345678"),
        ("+52 1 33 1234 5678", "+523312345678"),
        ("044 33 1234 5678", "+523312345678"),
        ("045 33 1234 5678", "+523312345678"),
        ("01 33 1234 5678", "+523312345678"),
        ("+1 415 555 1234", "+14155551234"),
        ("+1 (415) 555-1234", "+14155551234"),
        ("33 1234 567", None),
        ("911", None),
        ("089", None),
        ("", None),
        ("+44 20 7946 0958", None),
        ("0331234567", None),
        ("+52 33 1234 56789", None),
        ("teléfono", None),
    ],
)
def test_normalize(raw, expected):
    assert phones.normalize(raw) == expected


def test_display():
    assert phones.display("+523312345678") == "33 1234 5678"
    assert phones.display("+524421234567") == "442 123 4567"
    assert phones.display("+14155551234") == "(415) 555 1234"


def test_expand_ranges_y_corte():
    start = datetime(2026, 12, 17, 16, 0, tzinfo=Z)
    result, cut = slots.expand_ranges([(start, start + timedelta(hours=3))], 30, 40)
    assert len(result) == 6 and not cut
    assert result[0][0] == start and result[-1][1] == start + timedelta(hours=3)
    result, cut = slots.expand_ranges([(start, start + timedelta(hours=3))], 30, 4)
    assert len(result) == 4 and cut


def test_expand_sin_repetidos_y_solo_completos():
    start = datetime(2026, 12, 17, 16, 0, tzinfo=Z)
    ranges = [(start, start + timedelta(minutes=50)), (start, start + timedelta(minutes=30))]
    result, _ = slots.expand_ranges(ranges, 30, 40)
    assert [s for s, _ in result] == [start]


def test_codigos():
    assert slots.slot_codes(3) == ["h1", "h2", "h3"]


def test_etiquetas_en_espanol():
    assert slots.moment_label(datetime(2026, 12, 10, 10, 0, tzinfo=Z), TZ, NOW) == "hoy 10:00 am"
    assert slots.moment_label(datetime(2026, 12, 11, 9, 30, tzinfo=Z), TZ, NOW) == "mañana 9:30 am"
    assert (
        slots.moment_label(datetime(2026, 12, 17, 17, 0, tzinfo=Z), TZ, NOW) == "jueves 17, 5:00 pm"
    )
    assert slots.moment_label(datetime(2026, 12, 12, 12, 0, tzinfo=Z), TZ, NOW) == (
        "sábado 12, 12:00 pm"
    )
    assert slots.moment_label(datetime(2027, 1, 7, 16, 0, tzinfo=Z), TZ, NOW) == (
        "jueves 7 de enero, 4:00 pm"
    )
    utc = datetime(2026, 12, 17, 23, 0, tzinfo=ZoneInfo("UTC"))
    assert slots.moment_label(utc, TZ, NOW) == "jueves 17, 5:00 pm"
    assert slots.today_label(NOW, TZ) == "jueves 10 de diciembre"


def _at(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute, tzinfo=Z)


@pytest.mark.parametrize(
    "preference, yes, no",
    [
        ("el viernes", _at(18, 16), _at(17, 16)),
        ("Viernes temprano", _at(18, 10), _at(18, 16)),
        ("mañana", _at(11, 16), _at(12, 16)),
        ("mañana en la tarde", _at(11, 16), _at(11, 10)),
        ("en la mañana", _at(17, 9), _at(17, 16)),
        ("el 17", _at(17, 16), _at(18, 16)),
        ("a las cinco", _at(17, 17), _at(17, 16)),
        ("el jueves a las 5 de la tarde", _at(17, 17), _at(18, 17)),
        ("en la noche", _at(17, 19, 30), _at(17, 18)),
        ("hoy", _at(10, 16), _at(11, 16)),
    ],
)
def test_preferencias(preference, yes, no):
    check = slots.preference_filter(preference, NOW, TZ)
    assert check is not None
    assert check(yes) and not check(no)


def test_preferencia_no_entendida():
    assert slots.preference_filter("cuando sea", NOW, TZ) is None
    assert slots.preference_filter("", NOW, TZ) is None


def test_transiciones_encargo():
    assert states.can_task("reading", "review")
    assert states.can_task("review", "calling")
    assert states.can_task("calling", "done")
    assert states.can_task("calling", "cancelled")
    assert not states.can_task("done", "calling")
    assert not states.can_task("reading", "calling")
    assert not states.can_task("read_failed", "review")


def test_transiciones_persona():
    assert states.can_person("queued", "calling")
    assert states.can_person("calling", "rescheduled")
    assert states.can_person("calling", "queued")
    assert not states.can_person("confirmed", "cancelled")
    assert not states.can_person("voicemail", "calling")
    assert not states.can_person("queued", "confirmed")
    assert all(states.is_final(s) for s in ("voicemail", "rescheduled", "do_not_call"))


@pytest.mark.parametrize(
    "reason, voicemail, expected",
    [
        ("voicemail_reached", False, "voicemail"),
        ("dial_no_answer", False, "no_answer"),
        ("dial_busy", False, "no_answer"),
        ("user_declined", False, "no_answer"),
        ("dial_failed", False, "failed"),
        ("telephony_provider_permission_denied", False, "failed"),
        ("error_unknown", False, "failed"),
        ("user_hangup", False, "other"),
        ("agent_hangup", True, "voicemail"),
        ("max_duration_reached", False, "other"),
        ("user_requested_dnc", False, "do_not_call"),
        ("concurrency_limit_reached", False, outcomes.REQUEUE),
        (None, False, "failed"),
        ("algo_nuevo", False, "other"),
    ],
)
def test_motivos_de_fin(reason, voicemail, expected):
    assert outcomes.status_from_end(reason, voicemail) == expected


def test_resumen():
    counts = {"confirmed": 7, "rescheduled": 3, "cancelled": 1, "no_answer": 1, "excluded": 2}
    assert messages.summary_line(counts) == (
        "De 12: 7 confirmadas, 3 movidas, 1 canceló, 1 sin contestar."
    )
    assert messages.summary_line({"voicemail": 1, "wrong_person": 1}) == "De 2: 2 con recado."


def test_etiquetas_cortas_del_tablero_y_horario():
    moment = datetime(2026, 12, 16, 22, 30, tzinfo=ZoneInfo("UTC"))  # 4:30 pm en CDMX
    assert slots.short_day_label(moment, "America/Mexico_City") == "Mié 16"
    assert slots.hours_label(time(9), time(20)) == "9:00 am a 8:00 pm"
