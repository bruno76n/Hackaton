"""Implementación de `VoiceProvider` con Retell (SDK oficial `retell-sdk`).

Campos tomados de la documentación oficial de Retell: Create Phone Call
(`from_number`, `to_number`, `retell_llm_dynamic_variables`, `metadata`), Get Call,
webhooks (`event` + `call`, firma `X-Retell-Signature` con la llave de API) y
funciones personalizadas (`name`, `call`, `args`).
"""

from collections.abc import Mapping

import retell
from retell import AsyncRetell
from retell.lib.webhook_auth import verify

from app.core.models import CallEvent, FunctionCall
from app.voice.base import VoiceBusy, VoiceError

_EVENT_KINDS = {"call_started": "started", "call_ended": "ended", "call_analyzed": "analyzed"}
_FINISHED_STATUSES = {"ended", "not_connected", "error"}


def telnyx_sip_headers(username: str) -> dict[str, str]:
    """Telnyx con credenciales pide `X-Telnyx-Username` (guía oficial de Retell para Telnyx)."""
    return {"X-Telnyx-Username": username} if username else {}


class RetellVoice:
    def __init__(
        self,
        *,
        api_key: str,
        from_number: str,
        agent_id: str = "",
        sip_headers: dict[str, str] | None = None,
    ):
        self._api_key = api_key
        self._from_number = from_number
        self._agent_id = agent_id
        self._sip_headers = sip_headers or {}
        self._client = AsyncRetell(api_key=api_key, max_retries=1, timeout=15)

    async def start_call(
        self, *, to_number: str, variables: dict[str, str], metadata: dict[str, str]
    ) -> str:
        extra: dict = {"override_agent_id": self._agent_id} if self._agent_id else {}
        if self._sip_headers:
            extra["custom_sip_headers"] = self._sip_headers
        try:
            response = await self._client.call.create_phone_call(
                from_number=self._from_number,
                to_number=to_number,
                retell_llm_dynamic_variables=variables,
                metadata=metadata,
                **extra,
            )
        except retell.RateLimitError as exc:
            raise VoiceBusy(str(exc)) from exc
        except retell.APIError as exc:
            raise VoiceError(_short_error(exc)) from exc
        return response.call_id

    def verify_webhook(self, raw_body: bytes, headers: Mapping[str, str]) -> bool:
        signature = headers.get("x-retell-signature") or ""
        if not signature or not self._api_key:
            return False
        try:
            return bool(verify(raw_body.decode("utf-8"), self._api_key, signature))
        except Exception:
            return False

    def parse_call_event(self, payload: dict) -> CallEvent:
        raw_kind = str(payload.get("event") or "")
        return _call_to_event(
            payload.get("call") or {}, _EVENT_KINDS.get(raw_kind, "other"), raw_kind
        )

    def parse_function_call(self, payload: dict) -> FunctionCall:
        call = payload.get("call") or {}
        return FunctionCall(
            name=str(payload.get("name") or ""),
            call_id=str(call.get("call_id") or ""),
            args=payload.get("args") or {},
        )

    async def get_call(self, call_id: str) -> CallEvent:
        try:
            call = await self._client.call.retrieve(call_id)
        except retell.APIError as exc:
            raise VoiceError(_short_error(exc)) from exc
        return _call_to_event(call.model_dump(), "polled", "get_call")


def _call_to_event(call: dict, kind: str, raw_kind: str) -> CallEvent:
    analysis = call.get("call_analysis") or {}
    duration_ms = call.get("duration_ms")
    metadata = call.get("metadata") or {}
    return CallEvent(
        kind=kind,
        raw_kind=raw_kind,
        call_id=str(call.get("call_id") or ""),
        ended_reason=call.get("disconnection_reason"),
        duration_s=round(duration_ms / 1000) if isinstance(duration_ms, int | float) else None,
        recording_url=call.get("recording_url"),
        summary=analysis.get("call_summary"),
        in_voicemail=bool(analysis.get("in_voicemail")),
        is_finished=call.get("call_status") in _FINISHED_STATUSES,
        metadata={str(k): str(v) for k, v in metadata.items()}
        if isinstance(metadata, dict)
        else {},
    )


def _short_error(exc: Exception) -> str:
    return str(exc).splitlines()[0][:200]
