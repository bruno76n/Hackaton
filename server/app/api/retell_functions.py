"""Funciones que el agente de voz llama a mitad de la llamada (horarios y resultado).

La persona se identifica por el `call_id` de la llamada, nunca por lo que diga el
modelo. Cada respuesta trae `say` (qué decirle a la persona, en español natural y
sin códigos) y `next` (qué hacer después), y deja un evento legible para la fila de
esa persona en «En vivo». Seguridad: el secreto `?k=FUNCTIONS_SECRET` en la URL y,
si hay llave de voz, la firma del proveedor. Ver docs/21-llamadas-retell.md.
"""

import hmac
import re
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
        return JSONResponse({"ok": False, "next": messages.FN_UNKNOWN_CALL})
    return JSONResponse(await handler(person, call, settings))


async def _person_for(call: FunctionCall) -> dict | None:
    return await repo.person_by_call_id(call.call_id) if call.call_id else None


# ---------- Etiquetas y eventos ----------


def _now() -> datetime:
    return datetime.now(ZoneInfo("UTC"))


def _label(slot: dict, settings) -> str:
    """«jueves 17, 4:00 pm»: lo que oye el agente."""
    return slots.moment_label(slot["starts_at"], settings.business_tz, _now())


def _short(slot: dict, settings) -> str:
    """«jue 17, 4:00 pm»: lo que se lee en la fila de «En vivo»."""
    label = _label(slot, settings)
    if label.startswith(("hoy", "mañana")):
        return label
    local = slot["starts_at"].astimezone(ZoneInfo(settings.business_tz))
    day = slots.short_day_label(slot["starts_at"], settings.business_tz).lower()
    return f"{day}, {slots.time_label(local)}"


def _views(chosen: list[dict], settings) -> list[dict]:
    return [{"code": s["code"], "label": _label(s, settings)} for s in chosen]


async def _event(person: dict, kind: str, text: str) -> None:
    await repo.add_event(person["task_id"], kind, text, person["id"])


def _nearest(target: datetime, free: list[dict], tz: str) -> list[dict]:
    """Los dos libres más cercanos a `target`: el más cercano y, si hay, el más cercano de
    otro día, para que la persona pueda elegir entre dos días."""
    ordered = sorted(free, key=lambda s: (abs(s["starts_at"] - target), s["starts_at"]))
    if not ordered:
        return []
    first = ordered[0]
    rest = ordered[1:]
    zone = ZoneInfo(tz)
    first_day = first["starts_at"].astimezone(zone).date()
    other_day = [s for s in rest if s["starts_at"].astimezone(zone).date() != first_day]
    second = (other_day or rest)[:1]
    return [first, *second]


def _wants(raw) -> bool:
    return raw is True or str(raw).strip().lower() in ("true", "1", "si", "sí", "yes")


def _time_check(raw: str):
    """«16:00», «4», «4:30 pm» → filtro de hora exacta (4 = 4:00 o 16:00); None si no se
    entiende."""
    match = re.search(r"(\d{1,2})(?:[:.](\d{2}))?", raw)
    if not match:
        return None
    hour, minute = int(match.group(1)), int(match.group(2) or 0)
    if "pm" in raw.lower() and hour < 12:
        hour += 12

    def check(local: datetime) -> bool:
        return local.minute == minute and local.hour in (hour, hour + 12)

    return check


def _no_slots() -> dict:
    return {"slots": [], "say": messages.SAY_NO_SLOTS, "next": messages.NEXT_NO_SLOTS}


async def _slot_gone(person: dict, wanted: dict, free: list[dict], settings, key: str) -> dict:
    """Pidió un horario apartado o tomado por otra persona: avisar y dar los dos más cercanos."""
    await _event(person, "slot_busy", messages.ev_slot_busy(_short(wanted, settings)))
    nearest = _nearest(wanted["starts_at"], free, settings.business_tz)
    if not nearest:
        return {"ok": False, key: [], "say": messages.SAY_NO_SLOTS, "next": messages.NEXT_NO_SLOTS}
    labels = [_label(s, settings) for s in nearest]
    return {
        "ok": False,
        key: _views(nearest, settings),
        "say": messages.say_slot_gone(labels),
        "next": messages.NEXT_ALTERNATIVES,
    }


# ---------- Funciones ----------


async def get_available_slots(person: dict, call: FunctionCall, settings) -> dict:
    """Horarios libres para esta persona. Opcionales: `preference` (día o parte del día),
    `time` (la hora exacta que pidió) y `latest_first` (lo más tarde primero)."""
    tz = settings.business_tz
    free = await repo.available_slots(person["task_id"], person["id"])
    if not free:
        return _no_slots()
    check = slots.preference_filter(str(call.args.get("preference") or ""), _now(), tz)
    time_check = _time_check(str(call.args.get("time") or ""))
    if time_check is not None:
        return await _requested(person, settings, free, check, time_check)

    chosen, say = free, messages.say_slots
    if check is not None:
        matching = [s for s in free if check(s["starts_at"])]
        if matching:
            chosen = matching
        else:
            say = messages.say_no_match
    if _wants(call.args.get("latest_first")) and say is not messages.say_no_match:
        chosen = sorted(chosen, key=lambda s: s["starts_at"], reverse=True)
        say = messages.say_latest
    offered = chosen[:MAX_OFFERED]
    await _event(person, "offered", messages.ev_offered([_short(s, settings) for s in offered]))
    return {
        "slots": _views(offered, settings),
        "say": say([_label(s, settings) for s in offered]),
        "next": messages.NEXT_OFFER,
    }


async def _requested(person: dict, settings, free: list[dict], day_check, time_check) -> dict:
    """La persona pidió un día y hora concretos: libre, ocupado o inexistente."""
    zone = ZoneInfo(settings.business_tz)

    def asked(slot: dict) -> bool:
        day_ok = day_check is None or day_check(slot["starts_at"])
        return day_ok and time_check(slot["starts_at"].astimezone(zone))

    all_slots = await repo.get_slots(person["task_id"])
    candidates = [s for s in all_slots if asked(s)]
    free_ids = {s["id"] for s in free}
    available = [s for s in candidates if s["id"] in free_ids]
    if available:
        wanted = available[0]
        await _event(person, "offered", messages.ev_offered([_short(wanted, settings)]))
        return {
            "slots": _views([wanted], settings),
            "say": messages.say_requested_free(_label(wanted, settings)),
            "next": messages.NEXT_REQUESTED_FREE,
        }
    if candidates:
        response = await _slot_gone(person, candidates[0], free, settings, "slots")
        response.pop("ok")
        return response
    # Ese horario no existe: lo más parecido, primero el día que pidió.
    same_day = [s for s in free if day_check is None or day_check(s["starts_at"])]
    nearest = (same_day or free)[:2]
    await _event(person, "offered", messages.ev_offered([_short(s, settings) for s in nearest]))
    return {
        "slots": _views(nearest, settings),
        "say": messages.say_slot_missing([_label(s, settings) for s in nearest]),
        "next": messages.NEXT_ALTERNATIVES,
    }


async def hold_slot(person: dict, call: FunctionCall, settings) -> dict:
    code = str(call.args.get("slot_code") or "").strip().lower()
    before = await repo.slot_by_code(person["task_id"], code)
    slot = await repo.hold_slot(person["task_id"], person["id"], code, settings.hold_seconds)
    if slot is not None:
        label = _label(slot, settings)
        if not (before and before["status"] == "held" and before["held_by"] == person["id"]):
            await _event(person, "held", messages.ev_held(_short(slot, settings)))
        return {
            "ok": True,
            "code": code,
            "label": label,
            "say": messages.say_held(label),
            "next": messages.NEXT_HELD,
        }
    free = await repo.available_slots(person["task_id"], person["id"])
    if before is not None:
        return await _slot_gone(person, before, free, settings, "alternatives")
    return _unknown_code(free, settings)


def _unknown_code(free: list[dict], settings) -> dict:
    """El modelo mandó un código que no existe: no se le dice nada raro a la persona."""
    if not free:
        return {"ok": False, "alternatives": [], "say": messages.SAY_NO_SLOTS,
                "next": messages.NEXT_NO_SLOTS}  # fmt: skip
    offered = free[:2]
    return {
        "ok": False,
        "alternatives": _views(offered, settings),
        "say": messages.say_slots([_label(s, settings) for s in offered]),
        "next": messages.NEXT_UNKNOWN_CODE,
    }


async def confirm_slot(person: dict, call: FunctionCall, settings) -> dict:
    code = str(call.args.get("slot_code") or "").strip().lower()
    slot = await repo.slot_by_code(person["task_id"], code)
    if slot is None:
        return _unknown_code(await repo.available_slots(person["task_id"], person["id"]), settings)
    label = _label(slot, settings)
    done = {"ok": True, "label": label, "say": messages.say_confirmed(label),
            "next": messages.NEXT_GOODBYE}  # fmt: skip
    if person["new_slot_id"] == slot["id"]:
        return done  # ya estaba confirmado: no se repite nada
    text = messages.ev_outcome("rescheduled", slot_label=_short(slot, settings))
    if await repo.confirm_slot(person["task_id"], person["id"], code, text):
        return done
    if states.is_final(person["status"]):
        return {"ok": False, "next": messages.NEXT_ALREADY_CLOSED}
    free = await repo.available_slots(person["task_id"], person["id"])
    return await _slot_gone(person, slot, free, settings, "alternatives")


async def record_outcome(person: dict, call: FunctionCall, settings) -> dict:
    outcome = str(call.args.get("outcome") or "").strip()
    note = str(call.args.get("note") or "").strip()[:500]
    if outcome not in states.AGENT_OUTCOMES:
        outcome = "other"
    if await dispatcher.close_person(person, outcome, note):
        return {"ok": True, "next": messages.NEXT_GOODBYE}
    return {"ok": False, "next": messages.NEXT_ALREADY_CLOSED}


_HANDLERS = {
    "get_available_slots": get_available_slots,
    "hold_slot": hold_slot,
    "confirm_slot": confirm_slot,
    "record_outcome": record_outcome,
}
