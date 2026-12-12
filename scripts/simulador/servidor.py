"""Servidor de simulación: el servidor real de Ronda con un lector falso y una voz que
finge llamadas, para probar el panel, el MCP y el panel para agentes sin llaves.

La voz simulada no llama a nadie: espera unos segundos y le manda al propio servidor
las funciones y el webhook firmados que mandaría Retell, con guiones que se
turnan (mover, confirmar, buzón, cancelar, no contesta). Usa su propia base
`ronda_sim` y el código de acceso `demo-1234`. Ver scripts/simulador/LEEME.md.

Uso (desde la raíz del repositorio): cd server && uv run python ../scripts/simulador/servidor.py
"""

import asyncio
import os
import random
import sys
import uuid
from dataclasses import replace
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER_DIR))
os.environ.update(
    DATABASE_URL=os.environ.get(
        "SIM_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/ronda_sim"
    ),
    ACCESS_CODES="demo:demo-1234",
    TEST_PHONE_NUMBERS="+523312345678,+523323456789,+523334567890,+523345678901,+523356789012",
    FUNCTIONS_SECRET="secreto",
    CALLING_HOURS="00:00-23:59",
    RETELL_API_KEY="",
    PUBLIC_BASE_URL="",
    # Sin topes diarios: en el simulador se prueba muchas veces al día.
    MAX_TASKS_PER_CODE_PER_DAY="1000",
    MAX_CALLS_PER_DAY="10000",
)

import httpx  # noqa: E402
import uvicorn  # noqa: E402

import app.main as main  # noqa: E402
from tests.fakes import FakeReader, FakeVoice, signed  # noqa: E402

PORT = int(os.environ.get("SIM_PORT", "8000"))
BASE = f"http://127.0.0.1:{PORT}"
SAMPLE_CSV = Path(__file__).resolve().parents[2] / "referencias/ejemplos/agenda-ejemplo.csv"
SCRIPTS = ["reschedule", "confirm", "voicemail", "cancel", "no_answer", "reschedule"]


RUN_ID = uuid.uuid4().hex[:8]


class SimVoice(FakeVoice):
    async def start_call(self, *, to_number, variables, metadata):
        call_id = await super().start_call(
            to_number=to_number, variables=variables, metadata=metadata
        )
        # Ids únicos entre arranques: la base del simulador puede traer llamadas viejas.
        call_id = f"{call_id}_{RUN_ID}"
        self.started[-1]["call_id"] = call_id
        asyncio.get_running_loop().create_task(self.play(call_id, len(self.started) - 1, metadata))
        return call_id

    async def play(self, call_id, index, metadata):
        """Lo que haría Retell en una llamada, según el guion que le toca."""
        script = SCRIPTS[index % len(SCRIPTS)]
        async with httpx.AsyncClient(base_url=BASE) as c:

            async def fn(name, args):
                body, h = signed({"name": name, "call": {"call_id": call_id}, "args": args})
                r = await c.post(f"/retell/functions/{name}?k=secreto", content=body, headers=h)
                return r.json()

            await asyncio.sleep(random.uniform(1.5, 3.5))  # marcando
            if script != "no_answer":  # como Retell: call_started solo si conecta
                started = {"call_id": call_id, "call_status": "ongoing", "metadata": metadata}
                body, h = signed({"event": "call_started", "call": started})
                await c.post("/retell/webhook", content=body, headers=h)
            await asyncio.sleep(random.uniform(3, 6))  # en llamada
            reason = "agent_hangup"
            slots = []
            if script == "reschedule":
                slots = (await fn("get_available_slots", {"preference": "en la tarde"})).get(
                    "slots", []
                )
                if not slots:  # sin horarios libres, la persona solo confirma
                    script = "confirm"
            if script == "reschedule":
                code = slots[0]["code"]
                if (await fn("hold_slot", {"slot_code": code}))["ok"]:
                    await asyncio.sleep(2)
                    await fn("confirm_slot", {"slot_code": code})
            elif script == "confirm":
                await fn("record_outcome", {"outcome": "confirmed", "note": ""})
            elif script == "cancel":
                await fn(
                    "record_outcome", {"outcome": "cancelled", "note": "Ya no necesita la cita"}
                )
            elif script == "voicemail":
                reason = "voicemail_reached"
            else:
                reason = "dial_no_answer"
            await asyncio.sleep(1)
            call = {"call_id": call_id, "disconnection_reason": reason, "duration_ms": 38000,
                    "call_status": "ended", "metadata": metadata}  # fmt: skip
            body, h = signed({"event": "call_ended", "call": call})
            await c.post("/retell/webhook", content=body, headers=h)


class SimReader(FakeReader):
    """El lector falso solo entiende CSV; una foto (sin texto) se lee como la agenda de
    ejemplo, para probar «Probar con una agenda de ejemplo» de punta a punta."""

    async def read(self, *, file, **kwargs):
        if file is not None and not file.text:
            file = replace(file, text=SAMPLE_CSV.read_text())
        return await super().read(file=file, **kwargs)


main.build_reader = lambda settings: SimReader()
main.build_voice = lambda settings: SimVoice()
uvicorn.run(main.app, host="127.0.0.1", port=PORT, log_level="warning")
