"""Textos que arma el servidor: etiquetas de estado, eventos, resumen y errores.

Un solo lugar para todo texto en español que sale del servidor y llega a una
persona (en el panel o en la voz del agente). Los textos del panel viven en
panel/js/texts.js. Fuente: docs/31-diseno-y-textos.md.
"""

STATUS_LABELS = {
    "excluded": "No se llama",
    "queued": "En espera",
    "calling": "Llamando",
    "confirmed": "Confirmó",
    "rescheduled": "Movida",
    "cancelled": "Canceló",
    "notified": "Avisada",
    "no_slot": "Sin horario",
    "wrong_person": "Recado con otra persona",
    "do_not_call": "No quiere llamadas",
    "other": "Ver nota",
    "voicemail": "Recado en buzón",
    "no_answer": "No contestó",
    "failed": "No se pudo llamar",
}

# Errores de la API: código → mensaje que el panel puede mostrar tal cual.
ERRORS = {
    "unauthorized": "Ese código no funciona. Revísalo con quien te lo dio.",
    "not_found": "No encontré ese encargo.",
    "invalid_state": "Este encargo ya no se puede cambiar así.",
    "validation": "Revisa los datos: algo no está bien.",
    "limit_reached": "Se llegó al límite del demo por hoy.",
    "outside_hours": "Ahora no es horario de llamadas ({hours}).",
    "file_unreadable": "No pude abrir ese archivo. Prueba con otra foto, un Excel o un CSV.",
    "file_too_large": "El archivo pesa más de {mb} MB.",
    "server_error": "Algo falló de nuestro lado. Intenta de nuevo en un momento.",
}

READ_FAILED_NO_PEOPLE = (
    "No encontré nombres ni teléfonos en la foto. Prueba con otra foto o un Excel."
)
READ_FAILED_MODEL = "No pude leer la lista esta vez. Intenta de nuevo en un momento."
READ_NOTE_TRUNCATED = "La lista tenía {total} personas; solo se tomaron las primeras {max}."
READ_NOTE_SLOTS_TRUNCATED = "Había más horarios; solo se tomaron los primeros {max}."

EXCLUDED_DO_NOT_CALL = "Pidió que no le llamen"
EXCLUDED_STOPPED = "No le llamamos porque se detuvo la ronda."
APPROVE_COUNT_MISMATCH = "El número de llamadas no coincide con la lista: hay {n} para llamar."
APPROVE_NOBODY = "No hay nadie para llamar en la lista."
LIMIT_TASKS_PER_DAY = "Este código ya lanzó {max} encargos hoy, el máximo del demo."
LIMIT_CALLS_PER_DAY = "El demo ya hizo las llamadas que permite por hoy."
LIMIT_PEOPLE = "El demo permite hasta {max} personas por encargo."
LIMIT_SLOTS = "El demo permite hasta {max} horarios por encargo."


def first_name(name: str) -> str:
    parts = name.split()
    return parts[0] if parts else "Sin nombre"


# Eventos de la línea en vivo. `name` es el nombre completo; se usa el primero.
def ev_calling(name: str) -> str:
    return f"Llamando a {first_name(name)}…"


def ev_answered(name: str) -> str:
    return f"Contestó {name.strip() or 'Sin nombre'}"


def ev_outcome(status: str, name: str, note: str = "", slot_label: str = "") -> str:
    who = first_name(name)
    texts = {
        "confirmed": f"{who} confirmó su cita",
        "rescheduled": f"{who} pasó al {slot_label}",
        "cancelled": f"{who} canceló su cita",
        "notified": f"{who} recibió el aviso",
        "no_slot": f"{who} no encontró horario: {note}" if note else f"{who} no encontró horario",
        "wrong_person": f"Contestó otra persona por {who}; se dejó recado",
        "do_not_call": f"{who} pidió que no le llamen",
        "other": f"{who}: {note}" if note else f"{who}: ver nota",
        "voicemail": f"{who} no contestó; le dejamos recado",
        "no_answer": f"{who} no contestó",
        "failed": f"No se pudo llamar a {who}",
        "excluded": f"{who}: {note}" if note else f"{who} no se llama",
    }
    return texts[status]


def ev_task_done(summary: str) -> str:
    return f"Listo: {summary}"


# Resumen: (estado o estados, singular, plural), en el orden del documento.
_SUMMARY_PARTS = [
    (("confirmed",), "confirmada", "confirmadas"),
    (("rescheduled",), "movida", "movidas"),
    (("notified",), "avisada", "avisadas"),
    (("cancelled",), "canceló", "cancelaron"),
    (("no_slot",), "sin horario", "sin horario"),
    (("voicemail", "wrong_person"), "con recado", "con recado"),
    (("no_answer",), "sin contestar", "sin contestar"),
    (("failed",), "no se pudo llamar", "no se pudieron llamar"),
    (("do_not_call",), "no quiere llamadas", "no quieren llamadas"),
    (("other",), "con nota", "con nota"),
]


def summary_line(counts: dict[str, int]) -> str:
    """«De 12: 7 confirmadas, 3 movidas, 1 canceló, 1 sin contestar.» (sin ceros)."""
    total = sum(n for status, n in counts.items() if status != "excluded")
    parts = []
    for statuses, singular, plural in _SUMMARY_PARTS:
        n = sum(counts.get(s, 0) for s in statuses)
        if n:
            parts.append(f"{n} {singular if n == 1 else plural}")
    pending = counts.get("queued", 0) + counts.get("calling", 0)
    if pending:
        parts.append(f"{pending} pendientes" if pending > 1 else "1 pendiente")
    if not parts:
        return f"De {total}: nada todavía."
    return f"De {total}: {', '.join(parts)}."


# Respuestas de las funciones del agente de voz (las dice el agente, no el panel).
FN_NO_SLOTS = "Ya no hay horarios disponibles. Registra no_slot con lo que pidió la persona."
FN_NO_MATCH = "No hay horarios con esa preferencia; los más cercanos son estos."
FN_SLOTS_OK = "Estos son los horarios disponibles. Ofrece como máximo dos."
FN_SLOT_GONE = "Ese horario ya lo tomó alguien. Ofrece otro de estos."
FN_SLOT_UNKNOWN = "Ese código de horario no existe. Usa uno de estos."
FN_CONFIRM_FAILED = "No se pudo confirmar ese horario; ya no está libre. Ofrece otro."
FN_ALREADY_CLOSED = "El resultado de esta llamada ya quedó registrado."
FN_UNKNOWN_CALL = "No encontré esta llamada en el sistema."
FN_OK = "Listo, quedó registrado."
READER_NOT_CONFIGURED = "El lector no está configurado en el servidor (falta la llave)."
VOICE_NOT_CONFIGURED = "El servicio de llamadas no está configurado."
VOICE_BUSY = "No había líneas libres para llamar."
VOICE_CALL_FAILED = "La llamada no se pudo hacer."
