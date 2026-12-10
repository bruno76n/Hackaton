"""Modo seguro, «no llamar», horario de llamadas y topes."""

from datetime import datetime, time
from zoneinfo import ZoneInfo

from app.core import limits

TZ = "America/Mexico_City"
WINDOW = (time(8), time(21))


def test_horario_de_llamadas():
    z = ZoneInfo(TZ)
    assert limits.within_calling_hours(datetime(2026, 12, 10, 8, 0, tzinfo=z), WINDOW, TZ)
    assert limits.within_calling_hours(datetime(2026, 12, 10, 20, 59, tzinfo=z), WINDOW, TZ)
    assert not limits.within_calling_hours(datetime(2026, 12, 10, 21, 0, tzinfo=z), WINDOW, TZ)
    assert not limits.within_calling_hours(datetime(2026, 12, 10, 7, 59, tzinfo=z), WINDOW, TZ)
    # 03:00 UTC son las 21:00 del día anterior en México: fuera de horario.
    utc = datetime(2026, 12, 11, 3, 0, tzinfo=ZoneInfo("UTC"))
    assert not limits.within_calling_hours(utc, WINDOW, TZ)


def test_ventana_que_cruza_medianoche():
    z = ZoneInfo(TZ)
    night = (time(22), time(2))
    assert limits.within_calling_hours(datetime(2026, 12, 10, 23, 0, tzinfo=z), night, TZ)
    assert limits.within_calling_hours(datetime(2026, 12, 10, 1, 0, tzinfo=z), night, TZ)
    assert not limits.within_calling_hours(datetime(2026, 12, 10, 12, 0, tzinfo=z), night, TZ)


def test_modo_seguro_y_no_llamar():
    safe = {"+523311112222"}
    kw = {"safe_numbers": safe, "do_not_call": set()}
    assert limits.blocked_reason("+523311112222", safe_mode=True, **kw) is None
    assert limits.blocked_reason("+523399998888", safe_mode=True, **kw) == (
        "not_allowed_in_safe_mode"
    )
    assert limits.blocked_reason("+523399998888", safe_mode=False, **kw) is None
    assert limits.blocked_reason("", safe_mode=False, **kw) == "invalid_phone"
    dnc = {"safe_numbers": safe, "do_not_call": {"+523311112222"}}
    assert limits.blocked_reason("+523311112222", safe_mode=True, **dnc) == "do_not_call"


def test_topes_diarios():
    kw = {"max_tasks": 10, "max_calls": 150}
    assert limits.approve_error(tasks_today=0, calls_today=0, new_calls=20, **kw) is None
    assert limits.approve_error(tasks_today=10, calls_today=0, new_calls=1, **kw) == (
        "tasks_per_day"
    )
    assert limits.approve_error(tasks_today=1, calls_today=140, new_calls=11, **kw) == (
        "calls_per_day"
    )
    assert limits.approve_error(tasks_today=1, calls_today=140, new_calls=10, **kw) is None


def test_simultaneas():
    assert limits.can_start_call(calling_task=4, max_task=5, calling_all=9, max_all=10)
    assert not limits.can_start_call(calling_task=5, max_task=5, calling_all=5, max_all=10)
    assert not limits.can_start_call(calling_task=1, max_task=5, calling_all=10, max_all=10)


def test_inicio_del_dia_en_mexico():
    utc = datetime(2026, 12, 11, 3, 0, tzinfo=ZoneInfo("UTC"))
    start = limits.day_start(utc, TZ)
    assert start.isoformat() == "2026-12-10T00:00:00-06:00"
