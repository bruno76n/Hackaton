"""Flujo completo por la API con lector y voz falsos: leer, revisar, aprobar y llamar.

Cubre lo que se puede romper de verdad: modo seguro, editar fuera de revisión,
firma del webhook y del secreto de funciones, webhook repetido que no pisa un
resultado y regreso a la cola cuando no hay líneas.
"""

from pathlib import Path
from uuid import UUID

import pytest

from app import dispatcher
from tests.conftest import OTHER_CODE, TEST_CODE, TEST_PHONE
from tests.fakes import signed

H = {"X-Access-Code": TEST_CODE}
SAMPLE = Path(__file__).resolve().parents[2] / "referencias/ejemplos/agenda-ejemplo.csv"
PHONES = [TEST_PHONE, "+523311113333", "+523311114444"]
REQUEST = "La doctora no viene hoy. Pásalos al jueves o viernes en la tarde, de 4 a 7."


async def _create(client) -> dict:
    files = {"file": ("agenda.csv", SAMPLE.read_bytes(), "text/csv")}
    data = {"business_name": "Consultorio de la Dra. Ana Ruiz", "request_text": REQUEST}
    r = await client.post("/v1/tasks", headers=H, data=data, files=files)
    assert r.status_code == 202, r.text
    r = await client.get(f"/v1/tasks/{r.json()['id']}", headers=H)
    return r.json()


async def _ready(client, n: int) -> dict:
    """Encargo en revisión con `n` personas llamables (números de prueba)."""
    task = await _create(client)
    people = [{"name": f"Persona {i}", "phone": PHONES[i], "include": True} for i in range(n)]
    r = await client.put(f"/v1/tasks/{task['id']}/people", headers=H, json=people)
    assert r.status_code == 200, r.text
    return r.json()


async def _approve(client, task: dict) -> dict:
    r = await client.post(
        f"/v1/tasks/{task['id']}/approve", headers=H, json={"confirm_count": task["callable_count"]}
    )
    assert r.status_code == 200, r.text
    return r.json()


async def _fn(client, name: str, call_id: str, args: dict, k="secreto-de-funciones"):
    body, headers = signed({"name": name, "call": {"call_id": call_id}, "args": args})
    return await client.post(f"/retell/functions/{name}?k={k}", content=body, headers=headers)


async def _ended(client, call_id: str, reason: str, person_id: str = ""):
    call = {"call_id": call_id, "disconnection_reason": reason, "duration_ms": 42000,
            "call_status": "ended", "metadata": {"person_id": person_id}}  # fmt: skip
    body, headers = signed({"event": "call_ended", "call": call})
    return await client.post("/retell/webhook", content=body, headers=headers)


def _person(task: dict, name: str) -> dict:
    return next(p for p in task["people"] if p["name"] == name)


async def test_csv_de_ejemplo_da_lista_revisable(client):
    task = await _create(client)
    assert task["status"] == "review" and task["kind"] == "reschedule"
    assert len(task["people"]) == 8 and len(task["slots"]) == 12
    assert task["slots"][0]["code"] == "h1" and task["slots"][0]["label"].endswith("4:00 pm")
    assert _person(task, "Ana López")["original_label"] == "hoy 10:00 am"
    assert _person(task, "Ana López")["phone_display"] == "33 1234 5678"
    assert "invalid_phone" in _person(task, "Pedro Sánchez")["issues"]
    assert "invalid_phone" in _person(task, "Diego Castillo")["issues"]
    assert "duplicate_phone" in _person(task, "Lucía Morales")["issues"]
    assert _person(task, "Jorge Ramírez")["phone_e164"] == "+523345678901"
    assert _person(task, "Luis Hernández")["issues"] == ["not_allowed_in_safe_mode"]
    assert task["callable_count"] == 0


async def test_editar_en_revision_y_no_despues(client):
    task = await _ready(client, 2)
    assert task["callable_count"] == 2
    r = await client.put(
        f"/v1/tasks/{task['id']}/slots", headers=H,
        json=[{"from": "2026-12-17T16:00:00-06:00", "to": "2026-12-17T17:00:00-06:00"}],
    )  # fmt: skip
    assert [s["code"] for s in r.json()["slots"]] == ["h1", "h2"]
    r = await client.patch(f"/v1/tasks/{task['id']}", headers=H, json={"goal_summary": "Mover"})
    assert r.json()["goal_summary"] == "Mover"
    await _approve(client, task)
    r = await client.put(f"/v1/tasks/{task['id']}/people", headers=H, json=[])
    assert r.status_code == 409 and r.json()["error"]["code"] == "invalid_state"
    r = await client.patch(f"/v1/tasks/{task['id']}", headers=H, json={"goal_summary": "x"})
    assert r.json()["error"]["code"] == "invalid_state"


async def test_otro_codigo_no_ve_el_encargo(client):
    task = await _create(client)
    r = await client.get(f"/v1/tasks/{task['id']}", headers={"X-Access-Code": OTHER_CODE})
    assert r.status_code == 404


async def test_aprobar_con_conteo_equivocado(client):
    task = await _ready(client, 2)
    r = await client.post(f"/v1/tasks/{task['id']}/approve", headers=H, json={"confirm_count": 3})
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation"


async def test_llamada_completa(client, started_app):
    voice = started_app.state.voice
    before = len(voice.started)
    task = await _approve(client, await _ready(client, 2))
    assert task["status"] == "calling"
    calls = voice.started[before:]
    assert [c["to"] for c in calls] == PHONES[:2]
    assert calls[0]["person_name"] == "Persona 0" and calls[0]["kind"] == "reschedule"
    a, b = calls[0]["call_id"], calls[1]["call_id"]

    r = await _fn(client, "get_available_slots", a, {"preference": "el viernes"})
    offered = r.json()["slots"]
    assert len(offered) == 3 and "viernes" in offered[0]["label"]
    assert (await _fn(client, "hold_slot", a, {"slot_code": offered[0]["code"]})).json()["ok"]
    r = await _fn(client, "hold_slot", b, {"slot_code": offered[0]["code"]})
    assert r.json()["ok"] is False and r.json()["alternatives"]
    r = await _fn(client, "confirm_slot", a, {"slot_code": offered[0]["code"]})
    assert r.json()["ok"] is True
    r = await _fn(client, "record_outcome", b, {"outcome": "confirmed", "note": "Sí va"})
    assert r.json()["ok"] is True
    r = await _fn(client, "record_outcome", b, {"outcome": "cancelled", "note": "no"})
    assert r.json()["ok"] is False

    assert (await _ended(client, a, "agent_hangup")).status_code == 204
    assert (await _ended(client, b, "voicemail_reached")).status_code == 204
    assert (await _ended(client, b, "voicemail_reached")).status_code == 204  # repetido

    task = (await client.get(f"/v1/tasks/{task['id']}", headers=H)).json()
    assert task["status"] == "done"
    assert _person(task, "Persona 0")["status"] == "rescheduled"
    assert _person(task, "Persona 0")["new_slot_label"] == offered[0]["label"]
    assert _person(task, "Persona 1")["status"] == "confirmed"  # el webhook no lo pisa
    assert _person(task, "Persona 1")["duration_s"] == 42
    assert task["summary_line"] == "De 2: 1 confirmada, 1 movida."
    texts = [e["text"] for e in task["events"]]
    assert texts[0] == "Llamando a Persona…"
    assert f"Persona pasó al {offered[0]['label']}" in texts
    assert texts[-1] == "Listo: De 2: 1 confirmada, 1 movida."
    r = await client.get(f"/v1/tasks/{task['id']}/result.csv", headers=H)
    assert r.content.startswith("﻿".encode()) and "Movida" in r.text


async def test_sin_contestar_y_buzon(client, started_app):
    voice = started_app.state.voice
    before = len(voice.started)
    task = await _approve(client, await _ready(client, 2))
    a, b = (c["call_id"] for c in voice.started[before:])
    await _ended(client, a, "dial_no_answer")
    await _ended(client, b, "voicemail_reached")
    task = (await client.get(f"/v1/tasks/{task['id']}", headers=H)).json()
    assert [p["status"] for p in task["people"]] == ["no_answer", "voicemail"]
    assert task["status"] == "done"


async def test_firmas_invalidas(client):
    body, headers = signed({"event": "call_ended", "call": {"call_id": "x"}}, key="otra-llave")
    assert (await client.post("/retell/webhook", content=body, headers=headers)).status_code == 401
    r = await client.post("/retell/webhook", json={"event": "call_ended", "call": {}})
    assert r.status_code == 401
    assert (await _fn(client, "record_outcome", "x", {}, k="malo")).status_code == 401
    body, headers = signed({"name": "record_outcome", "call": {"call_id": "x"}}, key="otra")
    r = await client.post(
        "/retell/functions/record_outcome?k=secreto-de-funciones", content=body, headers=headers
    )
    assert r.status_code == 401


async def test_sin_lineas_regresa_a_la_cola_una_vez(client, started_app):
    voice = started_app.state.voice
    task = await _ready(client, 1)
    voice.busy = True
    try:
        task = await _approve(client, task)
    finally:
        voice.busy = False
    assert task["people"][0]["status"] == "queued" and task["status"] == "calling"
    before = len(voice.started)
    await dispatcher.dispatch(UUID(task["id"]), started_app.state.settings, voice)
    assert len(voice.started) == before + 1


async def test_no_llamar_queda_guardado(client, started_app):
    # Usa el tercer número de prueba, que las demás pruebas no usan.
    voice = started_app.state.voice
    before = len(voice.started)
    task = await _create(client)
    people = [{"name": "No llamar", "phone": PHONES[2], "include": True}]
    task = (await client.put(f"/v1/tasks/{task['id']}/people", headers=H, json=people)).json()
    await _approve(client, task)
    call_id = voice.started[before]["call_id"]
    await _fn(client, "record_outcome", call_id, {"outcome": "do_not_call", "note": "No"})
    await _ended(client, call_id, "agent_hangup")
    again = await _create(client)
    r = await client.put(f"/v1/tasks/{again['id']}/people", headers=H, json=people)
    assert "do_not_call" in r.json()["people"][0]["issues"]


@pytest.mark.parametrize("status", ["review", "calling"])
async def test_cancelar(client, started_app, status):
    task = await _ready(client, 2)
    if status == "calling":
        task = await _approve(client, task)
    r = await client.post(f"/v1/tasks/{task['id']}/cancel", headers=H)
    assert r.json()["status"] == "cancelled"
    assert (await client.post(f"/v1/tasks/{task['id']}/cancel", headers=H)).status_code == 409


async def _started(client, call_id: str):
    call = {"call_id": call_id, "call_status": "ongoing", "metadata": {}}
    body, headers = signed({"event": "call_started", "call": call})
    return await client.post("/retell/webhook", content=body, headers=headers)


async def test_campos_para_la_pantalla_en_vivo(client, started_app):
    voice = started_app.state.voice
    before = len(voice.started)
    task = await _approve(client, await _ready(client, 2))
    a, b = (c["call_id"] for c in voice.started[before:])
    p0 = _person(task, "Persona 0")
    assert p0["call_started_at"] is None  # marcando

    assert (await _started(client, a)).status_code == 204
    assert (await _started(client, a)).status_code == 204  # repetido: un solo evento
    offered = (await _fn(client, "get_available_slots", a, {})).json()["slots"]
    await _fn(client, "hold_slot", a, {"slot_code": offered[0]["code"]})

    task = (await client.get(f"/v1/tasks/{task['id']}", headers=H)).json()
    p0 = _person(task, "Persona 0")
    assert p0["call_started_at"] and _person(task, "Persona 1")["call_started_at"] is None
    answered = [e for e in task["events"] if e["kind"] == "answered"]
    assert [e["text"] for e in answered] == ["Contestó Persona 0"]
    assert answered[0]["person_id"] == p0["id"]
    held = next(s for s in task["slots"] if s["code"] == offered[0]["code"])
    assert held["status"] == "held" and held["person_id"] == p0["id"]
    assert held["person_name"] == "Persona 0"
    assert held["day_label"] == "Jue 17" and held["time_label"] == "4:00 pm"
    free = next(s for s in task["slots"] if s["status"] == "free")
    assert free["person_id"] is None and free["person_name"] is None

    await _fn(client, "confirm_slot", a, {"slot_code": offered[0]["code"]})
    await _ended(client, a, "agent_hangup")
    await _ended(client, b, "dial_no_answer")  # no conectó: nunca llega call_started
    task = (await client.get(f"/v1/tasks/{task['id']}", headers=H)).json()
    taken = next(s for s in task["slots"] if s["code"] == offered[0]["code"])
    assert taken["status"] == "taken" and taken["person_name"] == "Persona 0"
    assert _person(task, "Persona 1")["call_started_at"] is None
    # Un call_started que llega tarde (después del call_ended) no la marca ni deja evento.
    await _started(client, b)
    task = (await client.get(f"/v1/tasks/{task['id']}", headers=H)).json()
    p1 = _person(task, "Persona 1")
    assert p1["call_started_at"] is None
    assert not [e for e in task["events"] if e["person_id"] == p1["id"] and e["kind"] == "answered"]


async def test_tus_rondas_y_horario_de_llamadas(client):
    task = await _create(client)
    rows = (await client.get("/v1/tasks", headers=H)).json()
    assert next(r for r in rows if r["id"] == task["id"])["request_text"] == REQUEST
    me = (await client.get("/v1/me", headers=H)).json()
    assert me["max_attempts_per_person"] == 2
    assert " a " in me["calling_hours_label"] and me["calling_hours_label"].endswith("m")
