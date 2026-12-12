"""Un agente simulado que usa el MCP de Ronda por HTTP real contra el servidor de
simulación: lista las herramientas, crea un encargo, lo lanza y lo sigue con
wait_for_updates hasta el resumen. El modo es el del cliente oficial de MCP.

Uso: cd server && uv run python ../scripts/simulador/agente-mcp.py [auto|legacy]
"""

import asyncio
import os
import sys

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

URL = f"http://127.0.0.1:{os.environ.get('SIM_PORT', '8000')}/mcp"
MODE = sys.argv[1] if len(sys.argv) > 1 else "auto"


def client():
    http = httpx2.AsyncClient(headers={"X-Access-Code": "demo-1234"}, timeout=40)
    return Client(streamable_http_client(URL, http_client=http), mode=MODE)


async def call(tool, args):
    async with client() as c:
        r = await c.call_tool(tool, args)
        if r.is_error:
            print("ERROR", tool, r.content[0].text)
            sys.exit(1)
        return r.structured_content


async def main():
    async with client() as c:
        print("herramientas:", [t.name for t in (await c.list_tools()).tools])
    task = await call(
        "create_task",
        {
            "business_name": "Consultorio Ruiz",
            "request_text": "Confírmales la cita de mañana.",
            "kind": "confirm",
            "goal_summary": "Confirmar las citas de mañana",
            "agent_instructions": "Confirma la cita de mañana a la hora que tiene.",
            "free_ranges": [],
            "people": [
                {
                    "name": "Ana López",
                    "phone": "33 1234 5678",
                    "original_at": "2026-12-12T10:00:00",
                },
                {
                    "name": "Luis Hernández",
                    "phone": "(33) 2345-6789",
                    "original_at": "2026-12-12T10:30:00",
                },
            ],
        },
    )
    print("lista para mostrar:")
    for p in task["people"]:
        print(
            "  ", p["name"], p["phone_display"], p["original_label"], p["status_label"], p["issues"]
        )
    print("se llamaría a", task["callable_count"], "→ (el agente pide confirmación aquí)")
    await call("start_calls", {"task_id": task["id"], "confirm_count": task["callable_count"]})
    cursor = 0
    while True:
        u = await call(
            "wait_for_updates", {"task_id": task["id"], "after_event": cursor, "timeout_s": 20}
        )
        for e in u["events"]:
            print("   evento:", e["text"])
        cursor = u["next_cursor"]
        if u["status"] != "calling":
            break
    print("RESULTADO:", u["status"], "·", u["summary_line"])
    print("TASK_ID", task["id"])


asyncio.run(main())
