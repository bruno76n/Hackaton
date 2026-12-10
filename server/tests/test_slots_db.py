"""Horarios apartados contra Postgres real: dos personas nunca en el mismo horario.

Son las 8 pruebas obligatorias de docs/22-horarios.md. Cada prueba crea su propio
encargo en `calling` con personas en llamada y horarios libres.
"""

import asyncio
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.core.review import PersonInput, review_people
from app.db import repo
from app.db.pool import get_pool
from tests.conftest import TEST_CODE

pytestmark = pytest.mark.usefixtures("started_app")
HOLD = 120


async def _task_with(people: int, slots: int):
    """Encargo en `calling` con `people` personas en llamada y `slots` horarios libres."""
    task_id = await repo.create_task(
        code=TEST_CODE, source="panel", business_name="Prueba", request_text="", file_name=None
    )
    reviewed = review_people(
        [PersonInput(name=f"Persona {i}", phone=f"33 1111 {i:04d}") for i in range(people)],
        safe_mode=False,
        safe_numbers=set(),
        do_not_call=set(),
    )
    start = datetime(2026, 12, 17, 16, 0, tzinfo=ZoneInfo("America/Mexico_City"))
    ranges = [(start + timedelta(minutes=30 * i), start + timedelta(minutes=30 * (i + 1)))
              for i in range(slots)]  # fmt: skip
    await repo.save_read_result(
        task_id, kind="reschedule", goal_summary="", agent_instructions="", slot_minutes=30,
        notes=[], people=reviewed, slots=ranges,
    )  # fmt: skip
    await repo.start_calling(task_id, people)
    persons = []
    for _ in range(people):
        persons.append((await repo.take_next_queued(task_id))["id"])
    return task_id, persons


async def _slot(task_id, code):
    return await repo.slot_by_code(task_id, code)


async def _expire_holds(task_id):
    async with get_pool().connection() as conn:
        await conn.execute(
            "UPDATE slots SET held_until = now() - interval '1 second' WHERE task_id = %s",
            (task_id,),
        )


async def test_dos_apartan_el_mismo_al_mismo_tiempo():
    task_id, (a, b) = await _task_with(2, 1)
    results = await asyncio.gather(
        repo.hold_slot(task_id, a, "h1", HOLD), repo.hold_slot(task_id, b, "h1", HOLD)
    )
    assert sum(r is not None for r in results) == 1


async def test_b_no_confirma_lo_que_a_tiene_apartado():
    task_id, (a, b) = await _task_with(2, 1)
    assert await repo.hold_slot(task_id, a, "h1", HOLD)
    assert await repo.confirm_slot(task_id, b, "h1", "B") is None
    slot = await _slot(task_id, "h1")
    assert slot["status"] == "held" and slot["held_by"] == a


async def test_apartado_vencido_lo_gana_otro():
    task_id, (a, b) = await _task_with(2, 1)
    assert await repo.hold_slot(task_id, a, "h1", HOLD)
    await _expire_holds(task_id)
    assert await repo.hold_slot(task_id, b, "h1", HOLD)
    assert (await _slot(task_id, "h1"))["held_by"] == b


async def test_apartar_otro_suelta_el_anterior():
    task_id, (a,) = await _task_with(1, 2)
    assert await repo.hold_slot(task_id, a, "h1", HOLD)
    assert await repo.hold_slot(task_id, a, "h2", HOLD)
    h1, h2 = await _slot(task_id, "h1"), await _slot(task_id, "h2")
    assert h1["status"] == "free" and h1["held_by"] is None
    assert h2["status"] == "held" and h2["held_by"] == a


async def test_confirmar_mueve_la_cita_sin_apartados_sueltos():
    task_id, (a,) = await _task_with(1, 3)
    await repo.hold_slot(task_id, a, "h1", HOLD)
    await repo.hold_slot(task_id, a, "h2", HOLD)
    slot = await repo.confirm_slot(task_id, a, "h2", "A pasó")
    assert slot is not None
    person = await repo.get_person(a)
    assert person["status"] == "rescheduled" and person["new_slot_id"] == slot["id"]
    slots = await repo.get_slots(task_id)
    assert [s["status"] for s in slots] == ["free", "taken", "free"]
    assert not any(s["held_by"] for s in slots)
    events = await repo.get_events(task_id)
    assert [e["kind"] for e in events] == ["slot_taken"]


async def test_confirmar_dos_veces_no_rompe_nada():
    task_id, (a,) = await _task_with(1, 2)
    assert await repo.confirm_slot(task_id, a, "h1", "A pasó")
    assert await repo.confirm_slot(task_id, a, "h1", "A pasó") is None
    assert await repo.confirm_slot(task_id, a, "h2", "A pasó") is None
    slots = await repo.get_slots(task_id)
    assert [s["status"] for s in slots] == ["taken", "free"]
    assert len(await repo.get_events(task_id)) == 1


async def test_al_terminar_la_llamada_se_sueltan_sus_apartados():
    task_id, (a,) = await _task_with(1, 1)
    await repo.hold_slot(task_id, a, "h1", HOLD)
    await repo.release_holds(a)
    assert (await _slot(task_id, "h1"))["status"] == "free"


async def test_diez_personas_compiten_por_tres_horarios():
    task_id, persons = await _task_with(10, 3)

    async def try_all(person):
        for code in ("h1", "h2", "h3"):
            if await repo.hold_slot(task_id, person, code, HOLD) and await repo.confirm_slot(
                task_id, person, code, "x"
            ):
                return code
        return None

    won = await asyncio.gather(*(try_all(p) for p in persons))
    assert sorted(c for c in won if c) == ["h1", "h2", "h3"]
    slots = await repo.get_slots(task_id)
    assert all(s["status"] == "taken" for s in slots)
    assert len({s["taken_by"] for s in slots}) == 3
    counts = await repo.count_people_by_status(task_id)
    assert counts == {"rescheduled": 3, "calling": 7}
