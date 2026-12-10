"""Estados del encargo y de cada persona, y qué transiciones son válidas.

Python puro. Es la referencia de docs/03-flujo.md en código: si una transición no
está aquí, no se hace. Mientras el encargo está en revisión, las personas
incluidas están en `queued` y las quitadas en `excluded`.
"""

TASK_TRANSITIONS: dict[str, set[str]] = {
    "reading": {"review", "read_failed"},
    "review": {"calling", "cancelled"},
    "calling": {"done", "cancelled"},
    "read_failed": set(),
    "done": set(),
    "cancelled": set(),
}

# Resultados que marca el agente con record_outcome (rescheduled lo marca confirm_slot).
AGENT_OUTCOMES = {
    "confirmed", "cancelled", "notified", "no_slot", "wrong_person", "do_not_call", "other",
}  # fmt: skip
CALL_OUTCOMES = {"voicemail", "no_answer", "failed"}
FINAL_PERSON_STATES = AGENT_OUTCOMES | CALL_OUTCOMES | {"rescheduled"}
PENDING_PERSON_STATES = {"queued", "calling"}

PERSON_TRANSITIONS: dict[str, set[str]] = {
    "excluded": {"queued"},
    "queued": {"calling", "excluded"},
    "calling": FINAL_PERSON_STATES | {"queued"},
    **{state: set() for state in FINAL_PERSON_STATES},
}

EDITABLE_TASK_STATES = {"review"}
CANCELLABLE_TASK_STATES = {"review", "calling"}


def can_task(current: str, new: str) -> bool:
    return new in TASK_TRANSITIONS.get(current, set())


def can_person(current: str, new: str) -> bool:
    return new in PERSON_TRANSITIONS.get(current, set())


def is_final(person_status: str) -> bool:
    return person_status in FINAL_PERSON_STATES
