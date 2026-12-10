"""Funciones que el agente de voz llama a mitad de la llamada (horarios y resultado).

La persona se identifica por el `call_id` de la llamada, nunca por lo que diga el
modelo. Las respuestas son cortas y en español para que el agente las use tal
cual. Seguridad: el secreto `?k=FUNCTIONS_SECRET` en la URL y, si hay llave de
voz, la firma del proveedor. Ver docs/21-llamadas-retell.md.
"""

import hmac
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse

from app import dispatcher
from app.core import messages, slots, states
from app.core.models import FunctionCall
from app.db import repo

router = APIRouter(prefix="/retell/functions")
MAX_OFFERED = 3


def _deny() -> JSONResponse:
    return JSONResponse({"error": {"code": "unauthorized", "message": "No autorizado"}}, 401)


@router.post("/{name}")
async def run_function(request: Request, name: str, k: str = Query("")) -> JSONResponse:
    settings = request.app.state.settings
    voice = request.app.state.voice
    raw = await request.body()
    secret_ok = bool(settings.functions_secret) and hmac.compare_digest(
        k.encode(), settings.functions_secret.encode()
    )
    if not secret_ok or voice is None or not voice.verify_webhook(raw, request.headers):
        return _deny()
    call = voice.parse_function_call(await request.json())
    handler = _HANDLERS.get(name)
    if handler is None:
        return JSONResponse({"error": {"code": "not_found", "message": "Función desconocida"}}, 404)
    person = await _person_for(call)
    if person is None:
        return JSONResponse({"ok": False, "message": messages.FN_UNKNOWN_CALL})
    return JSONResponse(await handler(person, call, settings))


async def _person_for(call: FunctionCall) -> dict | None:
    return await repo.person_by_call_id(call.call_id) if call.call_id else None


def _label(slot: dict, settings) -> str:
    return slots.moment_label(
        slot["starts_at"], settings.business_tz, datetime.now(ZoneInfo("UTC"))
    )


async def _offer(person: dict, settings, preference: str = "") -> tuple[list[dict], str]:
    """Hasta 3 horarios libres para esta persona, filtrados por su preferencia si se entiende."""
    free = await repo.available_slots(person["task_id"], person["id"])
    if not free:
        return [], messages.FN_NO_SLOTS
    check = slots.preference_filter(preference, datetime.now(ZoneInfo("UTC")), settings.business_tz)
    message = messages.FN_SLOTS_OK
    chosen = free
    if check is not None:
        matching = [s for s in free if check(s["starts_at"])]
        if matching:
            chosen = matching
        else:
            message = messages.FN_NO_MATCH
    offered = [{"code": s["code"], "label": _label(s, settings)} for s in chosen[:MAX_OFFERED]]
    return offered, message


async def get_available_slots(person: dict, call: FunctionCall, settings) -> dict:
    offered, message = await _offer(person, settings, str(call.args.get("preference") or ""))
    return {"slots": offered, "message": message}


async def hold_slot(person: dict, call: FunctionCall, settings) -> dict:
    code = str(call.args.get("slot_code") or "").strip().lower()
    slot = await repo.hold_slot(person["task_id"], person["id"], code, settings.hold_seconds)
    if slot is not None:
        return {"ok": True, "code": code, "label": _label(slot, settings)}
    exists = await repo.slot_by_code(person["task_id"], code)
    alternatives, _ = await _offer(person, settings)
    message = messages.FN_SLOT_GONE if exists else messages.FN_SLOT_UNKNOWN
    if not alternatives:
        message = messages.FN_NO_SLOTS
    return {"ok": False, "message": message, "alternatives": alternatives}


async def confirm_slot(person: dict, call: FunctionCall, settings) -> dict:
    code = str(call.args.get("slot_code") or "").strip().lower()
    slot = await repo.slot_by_code(person["task_id"], code)
    if slot is None:
        alternatives, _ = await _offer(person, settings)
        return {"ok": False, "message": messages.FN_SLOT_UNKNOWN, "alternatives": alternatives}
    label = _label(slot, settings)
    if person["new_slot_id"] == slot["id"]:
        return {"ok": True, "label": label}  # ya estaba confirmado: no se repite nada
    text = messages.ev_outcome("rescheduled", person["name"], slot_label=label)
    if await repo.confirm_slot(person["task_id"], person["id"], code, text):
        return {"ok": True, "label": label}
    if states.is_final(person["status"]):
        return {"ok": False, "message": messages.FN_ALREADY_CLOSED}
    alternatives, _ = await _offer(person, settings)
    return {"ok": False, "message": messages.FN_CONFIRM_FAILED, "alternatives": alternatives}


async def record_outcome(person: dict, call: FunctionCall, settings) -> dict:
    outcome = str(call.args.get("outcome") or "").strip()
    note = str(call.args.get("note") or "").strip()[:500]
    if outcome not in states.AGENT_OUTCOMES:
        outcome = "other"
    if await dispatcher.close_person(person, outcome, note):
        return {"ok": True, "message": messages.FN_OK}
    return {"ok": False, "message": messages.FN_ALREADY_CLOSED}


_HANDLERS = {
    "get_available_slots": get_available_slots,
    "hold_slot": hold_slot,
    "confirm_slot": confirm_slot,
    "record_outcome": record_outcome,
}
