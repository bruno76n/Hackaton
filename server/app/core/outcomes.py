"""De cómo terminó una llamada al estado final de la persona. Python puro.

Se usa cuando el agente no registró resultado (no contestó, buzón, falla). Los
motivos de fin son los de la documentación oficial de Retell («Debug call
disconnection», `disconnection_reason`). Ver docs/21-llamadas-retell.md.
"""

# Volver a la cola una sola vez: Retell no tenía lugar para otra llamada.
REQUEUE = "requeue"

_VOICEMAIL = {"voicemail_reached"}
_NO_ANSWER = {"dial_no_answer", "dial_busy", "user_declined", "ivr_reached"}
_REQUEUE = {"concurrency_limit_reached"}
_DO_NOT_CALL = {"user_requested_dnc"}
_FAILED = {
    "dial_failed", "invalid_destination", "telephony_provider_permission_denied",
    "telephony_provider_unavailable", "sip_routing_error", "marked_as_spam",
    "network_blocked", "no_valid_payment", "credit_exhausted", "budget_reached",
    "scam_detected", "registered_call_timeout",
}  # fmt: skip
# Plática normal que terminó sin resultado del agente: queda «other» con el resumen.
_TALKED = {
    "user_hangup", "agent_hangup", "inactivity", "max_duration_reached", "call_transfer",
    "call_take_over", "manual_stopped",
}  # fmt: skip


def status_from_end(reason: str | None, in_voicemail: bool = False) -> str:
    """Estado final según el motivo de fin. Puede regresar REQUEUE."""
    reason = (reason or "").strip()
    if reason in _REQUEUE:
        return REQUEUE
    if reason in _VOICEMAIL or (in_voicemail and reason not in _FAILED):
        return "voicemail"
    if reason in _NO_ANSWER:
        return "no_answer"
    if reason in _DO_NOT_CALL:
        return "do_not_call"
    if reason in _FAILED or reason.startswith("error_"):
        return "failed"
    if reason in _TALKED:
        return "other"
    return "failed" if not reason else "other"


def event_kind(status: str) -> str:
    """Tipo de evento para la línea en vivo."""
    return status if status in ("voicemail", "no_answer", "failed") else "outcome"
