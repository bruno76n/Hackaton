"""El MCP por HTTP de verdad, con el cliente oficial del SDK y lector y voz falsos.

Cubre lo que se puede romper: la puerta de acceso (con el código en el encabezado
o en la dirección, sin dejarlo en el log), que cada encargo sea del código
que lo creó, que `start_calls` exija el conteo exacto, que `exclude_people` deje
fuera solo a quien se quitó y la ronda completa siguiendo el avance con
`wait_for_updates`.
"""

import logging

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from app.main import HideAccessCode
from tests.conftest import OTHER_CODE, TEST_CODE, TEST_PHONE
from tests.fakes import signed

BASE = "http://127.0.0.1:8000"
PEOPLE = [
    {"name": "Ana López", "phone": TEST_PHONE, "original_at": "2026-12-12T10:00:00"},
    {"name": "Luis Hernández", "phone": "33 1111 3333", "original_at": "2026-12-12T10:30:00"},
    {"name": "Pedro Sánchez", "phone": "33 6789 012"},
]


def _mcp(app, code: str) -> Client:
    http = httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url=BASE, headers={"X-Access-Code": code}
    )
    return Client(streamable_http_client(f"{BASE}/mcp", http_client=http), raise_exceptions=True)


async def _call(app, code: str, tool: str, args: dict):
    async with _mcp(app, code) as client:
        return await client.call_tool(tool, args)


async def _ended(app, call_id: str, reason: str) -> None:
    call = {"call_id": call_id, "disconnection_reason": reason, "duration_ms": 30000,
            "call_status": "ended"}  # fmt: skip
    body, headers = signed({"event": "call_ended", "call": call})
    async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url=BASE) as c:
        assert (await c.post("/retell/webhook", content=body, headers=headers)).status_code == 204


async def test_puerta_de_acceso(started_app):
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=started_app), base_url=BASE
    ) as c:
        r = await c.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"
        r = await c.post("/mcp", headers={"X-Access-Code": "no-existe"}, json={})
        assert r.status_code == 401
        r = await c.get("/no-existe")
        assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
    async with _mcp(started_app, OTHER_CODE) as client:
        names = {t.name for t in (await client.list_tools()).tools}
    assert names == {
        "create_task", "get_task", "exclude_people", "start_calls", "wait_for_updates",
        "cancel_task",
    }  # fmt: skip


async def test_codigo_en_la_direccion(started_app):
    """Para los conectores de Claude en la web, que no mandan encabezados."""
    for path in (f"/mcp/{OTHER_CODE}", f"/mcp/{OTHER_CODE}/"):
        http = httpx2.AsyncClient(transport=httpx2.ASGITransport(app=started_app), base_url=BASE)
        async with Client(streamable_http_client(f"{BASE}{path}", http_client=http)) as client:
            names = {t.name for t in (await client.list_tools()).tools}  # initialize + tools/list
        assert "create_task" in names, path
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=started_app), base_url=BASE
    ) as c:
        for path in ("/mcp/no-existe", "/mcp/no-existe/"):
            r = await c.post(path, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
            assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"
        # El código de la dirección manda aunque venga un encabezado bueno.
        r = await c.post("/mcp/no-existe", headers={"X-Access-Code": OTHER_CODE}, json={})
        assert r.status_code == 401
        r = await c.post(f"/mcp/{OTHER_CODE}/otra-cosa", json={})
        assert r.status_code == 404


def test_el_codigo_no_queda_en_el_log():
    record = logging.LogRecord(
        "uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
        ("1.2.3.4:5", "POST", f"/mcp/{OTHER_CODE}", "1.1", 200), None,
    )  # fmt: skip
    HideAccessCode().filter(record)
    assert OTHER_CODE not in record.getMessage() and "/mcp/***" in record.getMessage()


async def test_ronda_completa_por_mcp(started_app):
    voice = started_app.state.voice
    r = await _call(started_app, OTHER_CODE, "create_task", {
        "business_name": "Consultorio Ruiz",
        "request_text": "Confírmales la cita de mañana.",
        "people": PEOPLE,
    })  # fmt: skip
    task = r.structured_content
    assert not r.is_error and task["status"] == "review"
    assert task["callable_count"] == 2  # Pedro trae el teléfono incompleto
    assert task["people"][2]["issues"] == ["invalid_phone"]
    assert task["goal_summary"]  # lo armó el lector con el texto del encargo

    # Otro código no lo ve.
    r = await _call(started_app, TEST_CODE, "get_task", {"task_id": task["id"]})
    assert r.is_error and "No encontré" in r.content[0].text

    # El conteo tiene que coincidir con la lista que vio la persona.
    r = await _call(
        started_app, OTHER_CODE, "start_calls", {"task_id": task["id"], "confirm_count": 3}
    )
    assert r.is_error
    before = len(voice.started)
    r = await _call(
        started_app, OTHER_CODE, "start_calls", {"task_id": task["id"], "confirm_count": 2}
    )
    assert not r.is_error and r.structured_content["status"] == "calling"
    calls = voice.started[before:]
    assert [c["to"] for c in calls] == [TEST_PHONE, "+523311113333"]

    r = await _call(
        started_app, OTHER_CODE, "wait_for_updates", {"task_id": task["id"], "timeout_s": 1}
    )
    first = r.structured_content
    assert first["events"] and first["status"] == "calling"
    assert [p["position"] for p in first["people"]] == [1, 2, 3]

    await _ended(started_app, calls[0]["call_id"], "voicemail_reached")
    await _ended(started_app, calls[1]["call_id"], "dial_no_answer")
    r = await _call(started_app, OTHER_CODE, "wait_for_updates", {
        "task_id": task["id"], "after_event": first["next_cursor"], "timeout_s": 5,
    })  # fmt: skip
    update = r.structured_content
    assert update["status"] == "done"
    assert update["summary_line"] == "De 2: 1 con recado, 1 sin contestar."
    assert all(e["id"] > first["next_cursor"] for e in update["events"])


async def test_cancelar_por_mcp(started_app):
    r = await _call(started_app, OTHER_CODE, "create_task", {
        "business_name": "Consultorio Ruiz", "request_text": "Avísales que no hay consulta.",
        "people": PEOPLE[:1], "kind": "notify", "goal_summary": "Avisar que no hay consulta",
        "agent_instructions": "Avisa que hoy no hay consulta.", "free_ranges": [],
    })  # fmt: skip
    task = r.structured_content
    assert task["kind"] == "notify" and task["slots"] == []
    r = await _call(started_app, OTHER_CODE, "cancel_task", {"task_id": task["id"]})
    assert r.structured_content["status"] == "cancelled"
    r = await _call(started_app, OTHER_CODE, "cancel_task", {"task_id": task["id"]})
    assert r.is_error


async def test_quitar_personas_antes_de_llamar(started_app):
    r = await _call(started_app, OTHER_CODE, "create_task", {
        "business_name": "Consultorio Ruiz", "request_text": "Confírmales la cita de mañana.",
        "people": PEOPLE,
    })  # fmt: skip
    task_id = r.structured_content["id"]

    r = await _call(
        started_app, OTHER_CODE, "exclude_people", {"task_id": task_id, "positions": [2]}
    )
    task = r.structured_content
    assert task["callable_count"] == 1
    assert [p["included"] for p in task["people"]] == [True, False, True]
    assert task["people"][2]["issues"] == ["invalid_phone"]  # la revisión se vuelve a hacer

    r = await _call(
        started_app, OTHER_CODE, "exclude_people", {"task_id": task_id, "positions": []}
    )
    assert r.structured_content["callable_count"] == 2

    await _call(started_app, OTHER_CODE, "exclude_people", {"task_id": task_id, "positions": [2]})
    before = len(started_app.state.voice.started)
    r = await _call(
        started_app, OTHER_CODE, "start_calls", {"task_id": task_id, "confirm_count": 1}
    )
    assert not r.is_error
    assert [c["to"] for c in started_app.state.voice.started[before:]] == [TEST_PHONE]

    # Ya llamando, la lista no se cambia.
    r = await _call(
        started_app, OTHER_CODE, "exclude_people", {"task_id": task_id, "positions": []}
    )
    assert r.is_error
    await _call(started_app, OTHER_CODE, "cancel_task", {"task_id": task_id})
