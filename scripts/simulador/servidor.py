"""Servidor de simulación: el servidor real de Ronda con un lector falso y una voz que
finge llamadas, para probar el panel, el MCP y el panel para agentes sin llaves.

La voz simulada no llama a nadie: espera unos segundos y le manda al propio servidor
las funciones y el webhook firmados que mandaría Retell, con guiones que se
turnan (mover, confirmar, buzón, cancelar, no contesta). Usa su propia base
`ronda_sim` y el código de acceso `demo-1234`. Ver scripts/simulador/LEEME.md.

Para el video hay además un escenario con papeles fijos por teléfono (aparta, clave,
cancela, buzón, viernes) que se activa por encargo con `POST /__sim/escenario`; lo usa
scripts/simulador/escenario-video.mjs. Los demás encargos siguen con los guiones que
se turnan.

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


# Escenario del video, por encargo: teléfono → papel, lo que dijo el agente y quién ya
# apartó el jueves (el 2 pide ese horario después, como en la vida real).
SCENES: dict[str, dict] = {}
ROLES = ("aparta", "clave", "cancela", "buzon", "viernes")


class SimCall:
    """Una llamada simulada: manda funciones y webhooks firmados como Retell."""

    def __init__(self, client, call_id, metadata):
        self.c, self.call_id, self.metadata = client, call_id, metadata

    async def fn(self, name, args):
        body, h = signed({"name": name, "call": {"call_id": self.call_id}, "args": args})
        r = await self.c.post(f"/retell/functions/{name}?k=secreto", content=body, headers=h)
        return r.json()

    async def started(self):  # como Retell: call_started solo si conecta
        call = {"call_id": self.call_id, "call_status": "ongoing", "metadata": self.metadata}
        body, h = signed({"event": "call_started", "call": call})
        await self.c.post("/retell/webhook", content=body, headers=h)

    async def ended(self, reason, seconds):
        call = {"call_id": self.call_id, "disconnection_reason": reason,
                "duration_ms": int(seconds * 1000), "call_status": "ended",
                "metadata": self.metadata}  # fmt: skip
        body, h = signed({"event": "call_ended", "call": call})
        await self.c.post("/retell/webhook", content=body, headers=h)

    async def move(self, args, pause=3, think=0):
        """Pide horarios, aparta el primero y lo confirma. Regresa la primera respuesta.
        `think`: lo que tarda la persona en elegir después de oír las opciones."""
        offer = await self.fn("get_available_slots", args)
        if offer.get("slots"):
            await asyncio.sleep(think)
            code = offer["slots"][0]["code"]
            if (await self.fn("hold_slot", {"slot_code": code}))["ok"]:
                await asyncio.sleep(pause)
                await self.fn("confirm_slot", {"slot_code": code})
        return offer


class SimVoice(FakeVoice):
    async def start_call(self, *, to_number, variables, metadata):
        call_id = await super().start_call(
            to_number=to_number, variables=variables, metadata=metadata
        )
        # Ids únicos entre arranques: la base del simulador puede traer llamadas viejas.
        call_id = f"{call_id}_{RUN_ID}"
        self.started[-1]["call_id"] = call_id
        scene = SCENES.get(metadata.get("task_id", ""))
        if scene is not None:
            play = self.play_scene(call_id, metadata, scene, scene["roles"].get(to_number))
        else:
            play = self.play(call_id, len(self.started) - 1, metadata)
        asyncio.get_running_loop().create_task(play)
        return call_id

    async def play(self, call_id, index, metadata):
        """Lo que haría Retell en una llamada, según el guion que le toca."""
        script = SCRIPTS[index % len(SCRIPTS)]
        async with httpx.AsyncClient(base_url=BASE) as c:
            call = SimCall(c, call_id, metadata)
            await asyncio.sleep(random.uniform(1.5, 3.5))  # marcando
            if script != "no_answer":
                await call.started()
            await asyncio.sleep(random.uniform(3, 6))  # en llamada
            reason = "agent_hangup"
            if script == "reschedule":
                offer = await call.move({"preference": "en la tarde"}, pause=2)
                if not offer.get("slots"):  # sin horarios libres, la persona solo confirma
                    script = "confirm"
            if script == "confirm":
                await call.fn("record_outcome", {"outcome": "confirmed", "note": ""})
            elif script == "cancel":
                await call.fn(
                    "record_outcome", {"outcome": "cancelled", "note": "Ya no necesita la cita"}
                )
            elif script == "voicemail":
                reason = "voicemail_reached"
            elif script == "no_answer":
                reason = "dial_no_answer"
            await asyncio.sleep(1)
            await call.ended(reason, 38)

    async def play_scene(self, call_id, metadata, scene, role):
        """Los cinco papeles del video, con tiempos parecidos a una llamada real."""
        said = scene["said"].setdefault(role or "sin papel", [])
        loop = asyncio.get_running_loop()
        began = loop.time()
        async with httpx.AsyncClient(base_url=BASE) as c:
            call = SimCall(c, call_id, metadata)

            async def ask(args, think=2):
                offer = await call.move(args, think=think)
                said.append(offer.get("say", ""))

            if role == "aparta":  # contesta al primer timbre: «el jueves a las 4»
                await asyncio.sleep(2)
                await call.started()
                await asyncio.sleep(5)
                await ask({"preference": "el jueves", "time": "16:00"})
                scene["thursday_taken"].set()
                reason = "agent_hangup"
            elif role == "clave":  # contesta tarde y pide justo ese horario
                await asyncio.sleep(7)
                await call.started()
                await asyncio.sleep(4)
                await asyncio.wait_for(scene["thursday_taken"].wait(), 60)
                await ask({"preference": "el jueves", "time": "16:00"}, think=5)
                reason = "agent_hangup"
            elif role == "cancela":  # «No, mejor cancélela. Yo les marco después.»
                await asyncio.sleep(3)
                await call.started()
                await asyncio.sleep(7)
                note = "Prefiere cancelar; ella les marca después"
                await call.fn("record_outcome", {"outcome": "cancelled", "note": note})
                reason = "agent_hangup"
            elif role == "buzon":  # deja sonar hasta el buzón
                await asyncio.sleep(16)
                await call.started()
                await asyncio.sleep(8)
                reason = "voicemail_reached"
            elif role == "viernes":  # «El viernes en la tarde, lo más tarde que tenga.»
                await asyncio.sleep(4)
                await call.started()
                await asyncio.sleep(6)
                await ask({"preference": "el viernes en la tarde", "latest_first": True})
                reason = "agent_hangup"
            else:
                await asyncio.sleep(3)
                reason = "dial_no_answer"
            await asyncio.sleep(2)  # despedida
            await call.ended(reason, loop.time() - began)


async def start_scene(body: dict) -> dict:
    """Activa el escenario del video para un encargo: {"task_id", "roles": {tel: papel}}."""
    roles = {phone: role for phone, role in body.get("roles", {}).items() if role in ROLES}
    SCENES[str(body["task_id"])] = {"roles": roles, "said": {}, "thursday_taken": asyncio.Event()}
    return {"ok": True, "roles": roles}


async def scene_said(task_id: str) -> dict:
    """Lo que el agente dijo en cada papel (el `say` de las funciones)."""
    scene = SCENES.get(task_id)
    return {"said": scene["said"] if scene else {}}


class SimReader(FakeReader):
    """El lector falso solo entiende CSV; una foto (sin texto) se lee como la agenda de
    ejemplo, para probar «Probar con una agenda de ejemplo» de punta a punta."""

    async def read(self, *, file, **kwargs):
        if file is not None and not file.text:
            file = replace(file, text=SAMPLE_CSV.read_text())
        return await super().read(file=file, **kwargs)


main.build_reader = lambda settings: SimReader()
# Antes del MCP montado en «/», que se quedaría con cualquier ruta nueva.
main.app.add_api_route("/__sim/escenario", start_scene, methods=["POST"])
main.app.add_api_route("/__sim/escenario/{task_id}", scene_said, methods=["GET"])
main.app.router.routes[:0] = [main.app.router.routes.pop(), main.app.router.routes.pop()]
main.build_voice = lambda settings: SimVoice()
uvicorn.run(main.app, host="127.0.0.1", port=PORT, log_level="warning")
