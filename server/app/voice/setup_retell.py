"""Crea o actualiza en Retell el LLM y el agente de Ronda, importa el número y prueba.

Es idempotente: si RETELL_LLM_ID y RETELL_AGENT_ID existen, actualiza; si no, crea e
imprime los ids para ponerlos en las variables de entorno. No se configura nada a
mano en el tablero de Retell. Campos tomados de la referencia oficial (Create Retell
LLM, Create Agent, Import Phone Number, Create Phone Call) y del SDK `retell-sdk`.

Uso (desde server/):
    uv run python -m app.voice.setup_retell                     # LLM y agente
    uv run python -m app.voice.setup_retell --list-voices       # voces en español
    uv run python -m app.voice.setup_retell --import-number     # número de Telnyx
    uv run python -m app.voice.setup_retell --test-call +52...  # una llamada de prueba
"""

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from retell import Retell

from app.config import Settings, get_settings
from app.core import phones, slots
from app.voice.retell import telnyx_sip_headers

PROMPT_FILE = Path(__file__).with_name("prompt.md")
LLM_MODEL = "claude-5.5-haiku"  # rápido, buen español y buen uso de funciones
LANGUAGE = "es-419"  # español latinoamericano (la lista de Retell no trae es-MX)
FUNCTION_TIMEOUT_MS = 8000
MAX_CALL_MS = 3 * 60 * 1000
SILENCE_MS = 20 * 1000
# El recado lo arma el servidor en cada llamada (variable dinámica, según el encargo).
VOICEMAIL_TEXT = "{{voicemail_message}}"
SUMMARY_PROMPT = (
    "Resume la llamada en una o dos frases cortas en español de México: qué se acordó "
    "con la persona y cualquier cosa que pidió o preguntó."
)


def read_prompt() -> tuple[str, str]:
    """(primer mensaje, prompt general) desde prompt.md."""
    text = PROMPT_FILE.read_text()
    begin = text.split("<!-- begin_message -->")[1].split("<!-- general_prompt -->")[0]
    general = text.split("<!-- general_prompt -->")[1]
    return begin.strip(), general.strip()


def _custom_tool(settings: Settings, name: str, description: str, parameters: dict) -> dict:
    return {
        "type": "custom",
        "name": name,
        "description": description,
        "url": f"{settings.public_base_url.rstrip('/')}/retell/functions/{name}",
        "method": "POST",
        "query_params": {"k": settings.functions_secret},
        "parameters": parameters,
        "speak_during_execution": False,
        "speak_after_execution": True,
        "timeout_ms": FUNCTION_TIMEOUT_MS,
    }


def tools(settings: Settings) -> list[dict]:
    """Las funciones del agente. Descripciones de docs/23-prompt-agente.md."""
    code = {"type": "string", "description": "Slot code like h7, as returned before."}
    return [
        _custom_tool(
            settings,
            "get_available_slots",
            "Get up to 3 free appointment slots for this call. Optional `preference` in the "
            'caller\'s words, like "viernes" or "temprano". If the caller asks for an exact '
            "time, pass it in `time` (with the day in `preference`): the answer says if it is "
            'free or gives the two nearest. For "lo más tarde", set `latest_first`. Returns '
            "codes, labels, `say` (what to tell the caller) and `next` (what to do).",
            {
                "type": "object",
                "properties": {
                    "preference": {
                        "type": "string",
                        "description": "Day or part of day the caller wants, in their words.",
                    },
                    "time": {
                        "type": "string",
                        "description": "Exact time the caller asked for, 24-hour, like 16:00.",
                    },
                    "latest_first": {
                        "type": "boolean",
                        "description": "True when the caller wants the latest time available.",
                    },
                },
            },
        ),
        _custom_tool(
            settings,
            "hold_slot",
            "Reserve a slot for this caller before proposing it. Takes `slot_code`. If it "
            "fails, tell the caller what `say` says and offer the alternatives returned.",
            {"type": "object", "properties": {"slot_code": code}, "required": ["slot_code"]},
        ),
        _custom_tool(
            settings,
            "confirm_slot",
            "Confirm the slot the caller accepted. Takes `slot_code`. Marks the appointment "
            "as moved.",
            {"type": "object", "properties": {"slot_code": code}, "required": ["slot_code"]},
        ),
        _custom_tool(
            settings,
            "record_outcome",
            "Record how the call ended when the appointment was not moved. `outcome`: "
            "confirmed, cancelled, notified, no_slot, wrong_person, do_not_call, other. "
            "`note`: one short sentence in Spanish with what the caller said or asked.",
            {
                "type": "object",
                "properties": {
                    "outcome": {
                        "type": "string",
                        "enum": [
                            "confirmed",
                            "cancelled",
                            "notified",
                            "no_slot",
                            "wrong_person",
                            "do_not_call",
                            "other",
                        ],  # fmt: skip
                    },
                    "note": {"type": "string", "description": "One short sentence in Spanish."},
                },
                "required": ["outcome", "note"],
            },
        ),
        {
            "type": "end_call",
            "name": "end_call",
            "description": "Hang up after saying goodbye, once the outcome is recorded.",
        },
    ]


def llm_params(settings: Settings) -> dict:
    begin_message, general_prompt = read_prompt()
    return {
        "general_prompt": general_prompt,
        "begin_message": begin_message,
        "start_speaker": "agent",
        "general_tools": tools(settings),
        "model_config": {"type": "cascading", "primary": {"model": LLM_MODEL}, "temperature": 0.2},
    }


def agent_params(settings: Settings, llm_id: str, voice_id: str) -> dict:
    return {
        "agent_name": settings.product_name,
        "response_engine": {"type": "retell-llm", "llm_id": llm_id},
        "voice_id": voice_id,
        "language": LANGUAGE,
        "webhook_url": f"{settings.public_base_url.rstrip('/')}/retell/webhook",
        "webhook_events": ["call_started", "call_ended", "call_analyzed"],
        "end_call_after_silence_ms": SILENCE_MS,
        "max_call_duration_ms": MAX_CALL_MS,
        "voicemail_option": {"action": {"type": "static_text", "text": VOICEMAIL_TEXT}},
        "post_call_analysis_data": [
            {"type": "system-presets", "name": "call_summary", "description": SUMMARY_PROMPT}
        ],
    }


def spanish_voices(client: Retell) -> list:
    """Voces que parecen de español latino, las femeninas primero."""
    found = []
    for voice in client.voice.list():
        text = f"{voice.voice_name} {voice.accent or ''}".lower()
        if re.search(r"mexic|latin|spanish|español|espanol", text):
            found.append(voice)
    return sorted(found, key=lambda v: (v.gender != "female", v.provider != "elevenlabs"))


def setup(settings: Settings, client: Retell) -> None:
    if not settings.public_base_url or not settings.functions_secret:
        sys.exit("Faltan PUBLIC_BASE_URL o FUNCTIONS_SECRET.")
    params = llm_params(settings)
    if settings.retell_llm_id:
        llm = client.llm.update(settings.retell_llm_id, **params)
        print(f"LLM actualizado: {llm.llm_id}")
    else:
        llm = client.llm.create(**params)
        print(f"LLM creado. Pon en las variables: RETELL_LLM_ID={llm.llm_id}")

    voice_id = settings.retell_voice_id
    if not voice_id:
        voices = spanish_voices(client)
        if not voices:
            sys.exit("No encontré voces en español; corre --list-voices y pon RETELL_VOICE_ID.")
        voice_id = voices[0].voice_id
        print(f"Voz elegida: {voices[0].voice_name} ({voice_id}, {voices[0].provider})")

    agent = agent_params(settings, llm.llm_id, voice_id)
    if settings.retell_agent_id:
        result = client.agent.update(settings.retell_agent_id, **agent)
        print(f"Agente actualizado: {result.agent_id}")
    else:
        result = client.agent.create(**agent)
        print(f"Agente creado. Pon en las variables: RETELL_AGENT_ID={result.agent_id}")


def import_number(settings: Settings, client: Retell) -> None:
    needed = {
        "RETELL_FROM_NUMBER": settings.retell_from_number,
        "TELNYX_TERMINATION_URI": settings.telnyx_termination_uri,
        "TELNYX_SIP_USERNAME": settings.telnyx_sip_username,
        "TELNYX_SIP_PASSWORD": settings.telnyx_sip_password,
        "RETELL_AGENT_ID": settings.retell_agent_id,
    }
    missing = [name for name, value in needed.items() if not value]
    if missing:
        sys.exit(f"Faltan: {', '.join(missing)}")
    number = client.phone_number.import_(
        phone_number=settings.retell_from_number,
        termination_uri=settings.telnyx_termination_uri,
        sip_trunk_auth_username=settings.telnyx_sip_username,
        sip_trunk_auth_password=settings.telnyx_sip_password,
        outbound_agents=[{"agent_id": settings.retell_agent_id, "weight": 1}],
        nickname=settings.product_name,
        transport="TCP",
    )
    print(f"Número importado: {number.phone_number}")


def test_call(settings: Settings, client: Retell, to: str) -> None:
    """Una llamada suelta (sin encargo) para probar la línea y la voz."""
    e164 = phones.normalize(to)
    test_numbers = {phones.normalize(n) for n in settings.test_phone_numbers.split(",")}
    if not e164 or e164 not in test_numbers:
        sys.exit("Ese número no está en TEST_PHONE_NUMBERS. Solo se llama a números de prueba.")
    now = datetime.now(ZoneInfo(settings.business_tz))
    call = client.call.create_phone_call(
        from_number=settings.retell_from_number,
        to_number=e164,
        override_agent_id=settings.retell_agent_id,
        custom_sip_headers=telnyx_sip_headers(settings.telnyx_sip_username),
        retell_llm_dynamic_variables={
            "business_name": "Consultorio de prueba",
            "person_name": "Bruno",
            "original_label": "hoy 10:00 am",
            "kind": "confirm",
            "goal_summary": "Confirmar la cita de hoy",
            "agent_instructions": "Es una llamada de prueba. Pregunta si la cita sigue en pie.",
            "today_label": slots.today_label(now, settings.business_tz),
        },
        metadata={"test": "true"},
    )
    print(f"Llamada creada: {call.call_id}. Anótala en la bitácora.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--list-voices", action="store_true")
    parser.add_argument("--import-number", action="store_true")
    parser.add_argument("--test-call", metavar="NUMERO")
    args = parser.parse_args()
    settings = get_settings()
    if not settings.retell_api_key:
        sys.exit("Falta RETELL_API_KEY.")
    client = Retell(api_key=settings.retell_api_key)
    if args.list_voices:
        for v in spanish_voices(client):
            print(f"{v.voice_id}\t{v.voice_name}\t{v.gender}\t{v.accent or ''}\t{v.provider}")
    elif args.import_number:
        import_number(settings, client)
    elif args.test_call:
        test_call(settings, client, args.test_call)
    else:
        setup(settings, client)


if __name__ == "__main__":
    main()
