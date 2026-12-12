"""Webhook de llamadas: verifica la firma, ignora repetidos y cierra a cada persona.

Al conectar (`call_started`) guarda cuándo contestó y lo anuncia. Responde rápido
(204) y deja lo pesado (cerrar, liberar horarios, lanzar la siguiente llamada) como
tarea de fondo. El webhook nunca pisa un resultado que ya registró el agente: solo
agrega duración, motivo de fin, grabación y resumen.
"""

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Request, Response
from fastapi.responses import JSONResponse

from app import dispatcher
from app.core import messages
from app.core.models import CallEvent
from app.db import repo

router = APIRouter(prefix="/retell")


@router.post("/webhook")
async def webhook(request: Request, background: BackgroundTasks) -> Response:
    voice = request.app.state.voice
    raw = await request.body()
    if voice is None or not voice.verify_webhook(raw, request.headers):
        return JSONResponse({"error": {"code": "unauthorized", "message": "No autorizado"}}, 401)
    payload = await request.json()
    event = voice.parse_call_event(payload)
    if not event.call_id:
        return Response(status_code=204)
    person = await _person_for(event)
    task_id = person["task_id"] if person else None
    if not await repo.log_call_event(event.call_id, event.raw_kind, task_id, payload):
        return Response(status_code=204)  # repetido: ya se procesó
    if person is None:
        return Response(status_code=204)
    if event.kind == "started":
        # Retell solo manda call_started cuando la llamada conecta: ya contestó.
        if await repo.mark_answered(person["id"], event.call_id):
            await repo.add_event(
                person["task_id"], "answered", messages.ev_answered(person["name"]), person["id"]
            )
    elif event.kind == "ended":
        background.add_task(
            dispatcher.call_finished, person, event, request.app.state.settings, voice
        )
    elif event.kind == "analyzed":
        background.add_task(_save_analysis, person, event)
    return Response(status_code=204)


async def _person_for(event: CallEvent) -> dict | None:
    """Por `call_id`; si aún no se guardó (llamada que falló al instante), por metadata."""
    person = await repo.person_by_call_id(event.call_id)
    if person is None and event.metadata.get("person_id"):
        try:
            person = await repo.get_person(UUID(event.metadata["person_id"]))
        except ValueError:
            return None
    return person


async def _save_analysis(person: dict, event: CallEvent) -> None:
    await repo.save_call_details(person["id"], summary=event.summary)
