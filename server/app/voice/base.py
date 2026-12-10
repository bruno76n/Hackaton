"""Interfaz del proveedor de voz. Nada fuera de `voice/` sabe que existe Retell.

El día de mañana se cambia Retell por Dialmoose implementando esta interfaz; el
despachador, las funciones y el webhook solo usan esto y los tipos de core/models.py.
"""

from collections.abc import Mapping
from typing import Protocol

from app.core.models import CallEvent, FunctionCall


class VoiceBusy(Exception):
    """El proveedor no tiene lugar para otra llamada ahora (límite de simultáneas)."""


class VoiceError(Exception):
    """La llamada no se pudo crear por otro motivo."""


class VoiceProvider(Protocol):
    async def start_call(
        self, *, to_number: str, variables: dict[str, str], metadata: dict[str, str]
    ) -> str: ...  # regresa call_id

    def verify_webhook(self, raw_body: bytes, headers: Mapping[str, str]) -> bool: ...

    def parse_call_event(self, payload: dict) -> CallEvent: ...

    def parse_function_call(self, payload: dict) -> FunctionCall: ...

    async def get_call(self, call_id: str) -> CallEvent: ...
