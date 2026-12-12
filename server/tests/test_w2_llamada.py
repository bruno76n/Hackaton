"""La llamada clave del video: respuestas de las funciones pensadas para la voz y
eventos legibles por persona.

Cubre lo que no puede fallar en la demo: alguien pide un horario que ya apartó otra
persona y el agente recibe «ya no está disponible» con los dos libres más cercanos;
«lo más tarde que tenga»; ninguna respuesta trae códigos que se lean en voz alta; y
cada paso deja un evento con `person_id` y un texto sin el nombre (la fila ya lo tiene).
"""

import re

import pytest

from app.core import messages
from tests.conftest import OTHER_CODE
from tests.test_flow import PHONES, SAMPLE, _ended, _fn, _started

# Otro código de acceso: las demás pruebas ya gastan casi todo el tope diario del primero.
H = {"X-Access-Code": OTHER_CODE}


@pytest.fixture(autouse=True)
def _room_for_calls(started_app, monkeypatch):
    """Otras pruebas dejan llamadas «en curso» en la base: que no llenen el tope global."""
    monkeypatch.setattr(started_app.state.settings, "max_concurrent_calls_global", 1000)


CODE_OR_KEY = re.compile(r"\bh\d+\b|_")


def _spoken(task: dict, code: str) -> str:
    return messages.spoken_slot(next(s["label"] for s in task["slots"] if s["code"] == code))


async def _two_calls(client, started_app) -> tuple[dict, str, str]:
    """Encargo aprobado con dos personas en llamada; regresa sus `call_id`."""
    voice = started_app.state.voice
    files = {"file": ("agenda.csv", SAMPLE.read_bytes(), "text/csv")}
    data = {"business_name": "Consultorio de la Dra. Ana Ruiz", "request_text": "Mover"}
    task_id = (await client.post("/v1/tasks", headers=H, data=data, files=files)).json()["id"]
    people = [{"name": f"Persona {i}", "phone": PHONES[i], "include": True} for i in range(2)]
    await client.put(f"/v1/tasks/{task_id}/people", headers=H, json=people)
    before = len(voice.started)
    r = await client.post(f"/v1/tasks/{task_id}/approve", headers=H, json={"confirm_count": 2})
    assert r.status_code == 200, r.text
    task = r.json()
    a, b = (c["call_id"] for c in voice.started[before:])
    return task, a, b


async def _view(client, task: dict) -> dict:
    return (await client.get(f"/v1/tasks/{task['id']}", headers=H)).json()


def _texts(task: dict, person: dict) -> list[str]:
    return [e["text"] for e in task["events"] if e["person_id"] == person["id"]]


async def test_horario_ya_apartado_da_los_dos_mas_cercanos(client, started_app):
    task, a, b = await _two_calls(client, started_app)
    # Los horarios del lector falso: jue y vie de 4:00 a 7:00 pm, cada 30 min (h1…h12).
    r = await _fn(client, "get_available_slots", a, {"preference": "jueves", "time": "16:00"})
    first = r.json()
    assert [s["code"] for s in first["slots"]] == ["h1"]
    assert first["say"] == f"Sí, tengo libre {_spoken(task, 'h1')}."
    assert (await _fn(client, "hold_slot", a, {"slot_code": "h1"})).json()["ok"]

    # La clave: la otra persona pide justo ese horario.
    r = await _fn(client, "get_available_slots", b, {"preference": "el jueves", "time": "4"})
    busy = r.json()
    assert [s["code"] for s in busy["slots"]] == ["h2", "h7"]  # jue 4:30 y vie 4:00
    assert busy["say"] == (
        "Ese horario ya no está disponible. Los más cercanos libres son "
        f"{_spoken(task, 'h2')} y {_spoken(task, 'h7')}."
    )
    r = (await _fn(client, "hold_slot", b, {"slot_code": "h1"})).json()
    assert r["ok"] is False and [s["code"] for s in r["alternatives"]] == ["h2", "h7"]
    assert r["say"] == busy["say"]
    for answer in (first, busy, r):
        assert not CODE_OR_KEY.search(answer["say"])

    # Ya confirmado por A, sigue igual para B; B se queda con otro.
    assert (await _fn(client, "confirm_slot", a, {"slot_code": "h1"})).json()["ok"]
    r = (await _fn(client, "confirm_slot", b, {"slot_code": "h1"})).json()
    assert r["ok"] is False and r["say"].startswith("Ese horario ya no está disponible.")
    done = (await _fn(client, "confirm_slot", b, {"slot_code": "h2"})).json()
    assert done["ok"] and done["say"] == f"Listo, su cita queda {_spoken(task, 'h2')}."

    view = await _view(client, task)
    owners = [s["person_id"] for s in view["slots"] if s["status"] == "taken"]
    assert len(owners) == len(set(owners)) == 2
    pa, pb = view["people"]
    assert _texts(view, pb)[-1].startswith("Movió su cita a jue ")
    assert any(re.fullmatch(r"Pidió jue \d+, 4:00 pm, que ya estaba apartado", t)
               for t in _texts(view, pb))  # fmt: skip
    assert re.fullmatch(r"Apartó jue \d+, 4:00 pm", _texts(view, pa)[-2])
    await _ended(client, a, "agent_hangup")
    await _ended(client, b, "agent_hangup")


async def test_lo_mas_tarde_del_viernes(client, started_app):
    task, a, b = await _two_calls(client, started_app)
    args = {"preference": "el viernes en la tarde", "latest_first": True}
    r = (await _fn(client, "get_available_slots", a, args)).json()
    assert [s["code"] for s in r["slots"]] == ["h12", "h11", "h10"]
    assert r["say"] == (
        f"Lo más tarde que tengo es {_spoken(task, 'h12')}. También {_spoken(task, 'h11')}."
    )
    # Retell puede mandar el booleano como texto.
    r = (await _fn(client, "get_available_slots", b, {**args, "latest_first": "true"})).json()
    assert r["slots"][0]["code"] == "h12"
    # Un horario que no existe (3:00 pm): lo más cercano de ese día, sin evento de «apartado».
    r = await _fn(client, "get_available_slots", b, {"preference": "viernes", "time": "15:00"})
    assert r.json()["say"].startswith("Ese horario no lo tenemos.")
    await _ended(client, a, "agent_hangup")
    await _ended(client, b, "agent_hangup")


async def test_eventos_de_cada_paso_sin_el_nombre(client, started_app):
    voice = started_app.state.voice
    task, a, b = await _two_calls(client, started_app)
    assert voice.started[-2]["voicemail_message"].startswith(
        "Hola, Persona 0. Le llamamos de Consultorio de la Dra. Ana Ruiz: necesitamos cambiar"
    )
    await _started(client, a)
    view = await _view(client, task)
    pa, pb = view["people"]
    answered = [e for e in view["events"] if e["kind"] == "answered"]
    assert [(e["text"], e["person_id"]) for e in answered] == [("Contestó Persona 0", pa["id"])]

    r = (await _fn(client, "get_available_slots", a, {"preference": "jueves"})).json()
    assert r["say"] == f"Tengo libre {_spoken(task, 'h1')} o {_spoken(task, 'h2')}."
    r = await _fn(client, "record_outcome", a, {"outcome": "cancelled", "note": "Les marca"})
    assert r.json() == {"ok": True, "next": messages.NEXT_GOODBYE}
    await _ended(client, a, "agent_hangup")
    await _ended(client, b, "voicemail_reached")

    view = await _view(client, task)
    assert _texts(view, pa)[0] == "Llamando…"
    assert re.fullmatch(r"Le ofrecimos jue \d+, 4:00 pm y jue \d+, 4:30 pm", _texts(view, pa)[2])
    assert _texts(view, pa)[-1] == "Canceló su cita"
    assert _texts(view, pb) == ["Llamando…", "Contestó el buzón; le dejamos recado"]
    for event in view["events"]:  # solo «Contestó» lleva el nombre
        assert "Persona" not in event["text"] or event["kind"] == "answered"


def test_frases_para_la_voz():
    assert messages.spoken_slot("jueves 17, 4:30 pm") == "el jueves 17 a las 4:30 pm"
    assert messages.spoken_slot("hoy 1:00 pm") == "hoy a la 1:00 pm"
    assert messages.voicemail_message("notify", "Consultorio", "Ana", "jueves 17, 5:00 pm") == (
        "Hola, Ana. Le llamamos de Consultorio: tenemos un aviso sobre su cita del jueves 17 "
        "a las 5:00 pm. Por favor devuélvanos la llamada. Gracias."
    )
    assert messages.ev_outcome("no_answer") == "No contestó"
