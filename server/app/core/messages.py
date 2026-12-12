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


# Eventos de la línea en vivo. Cada fila de «En vivo» ya muestra el nombre, así que
# los textos de una persona no lo repiten: cuentan qué pasó en su llamada. La única
# excepción es «Contestó {nombre}»: el panel para agentes lo busca con el nombre.
EV_CALLING = "Llamando…"


def ev_answered(name: str) -> str:
    return f"Contestó {name.strip() or 'Sin nombre'}"


def ev_offered(labels: list[str]) -> str:
    """«Le ofrecimos jue 17, 4:00 pm y vie 18, 4:30 pm»."""
    return f"Le ofrecimos {' y '.join(labels[:2])}"


def ev_slot_busy(label: str) -> str:
    return f"Pidió {label}, que ya estaba apartado"


def ev_held(label: str) -> str:
    return f"Apartó {label}"


def ev_outcome(status: str, note: str = "", slot_label: str = "") -> str:
    texts = {
        "confirmed": "Confirmó su cita",
        "rescheduled": f"Movió su cita a {slot_label}",
        "cancelled": "Canceló su cita",
        "notified": "Recibió el aviso",
        "no_slot": f"No encontró horario: {note}" if note else "No encontró horario",
        "wrong_person": "Contestó otra persona; le dejamos recado",
        "do_not_call": "Pidió que no le llamen",
        "other": note or "Ver nota",
        "voicemail": "Contestó el buzón; le dejamos recado",
        "no_answer": "No contestó",
        "failed": "No se pudo llamar",
        "excluded": note or "No se llama",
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


# Respuestas de las funciones del agente de voz. `say` es lo que el agente le dice a la
# persona (con sus palabras); `next` es qué hacer después y no se lee en voz alta.
# Nunca llevan códigos internos. Ver docs/21-llamadas-retell.md («Funciones»).
def spoken_slot(label: str) -> str:
    """«jueves 17, 4:30 pm» → «el jueves 17 a las 4:30 pm»; «hoy 1:00 pm» → «hoy a la 1:00 pm»."""
    clock = " ".join(label.split()[-2:])
    day = label[: -len(clock)].rstrip(", ")
    article = "a la" if clock.startswith("1:") else "a las"
    prefix = "" if day in ("hoy", "mañana") else "el "
    return f"{prefix}{day} {article} {clock}"


def _options(labels: list[str]) -> str:
    spoken = [spoken_slot(label) for label in labels[:2]]
    return " o ".join(spoken)


def say_slots(labels: list[str]) -> str:
    return f"Tengo libre {_options(labels)}."


def say_latest(labels: list[str]) -> str:
    text = f"Lo más tarde que tengo es {spoken_slot(labels[0])}."
    return text if len(labels) < 2 else f"{text} También {spoken_slot(labels[1])}."


def say_no_match(labels: list[str]) -> str:
    return f"Ese día no tengo lugar. Lo más cercano es {_options(labels)}."


def say_requested_free(label: str) -> str:
    return f"Sí, tengo libre {spoken_slot(label)}."


def say_slot_gone(labels: list[str]) -> str:
    """Lo que dice el agente cuando piden un horario que ya está apartado o tomado."""
    nearest = " y ".join(spoken_slot(label) for label in labels[:2])
    many = "Los más cercanos libres son" if len(labels) > 1 else "El más cercano libre es"
    return f"Ese horario ya no está disponible. {many} {nearest}."


def say_slot_missing(labels: list[str]) -> str:
    return f"Ese horario no lo tenemos. Lo más cercano es {_options(labels)}."


def say_held(label: str) -> str:
    return f"¿Le queda {spoken_slot(label)}?"


def say_confirmed(label: str) -> str:
    return f"Listo, su cita queda {spoken_slot(label)}."


_VOICEMAIL_REASON = {
    "reschedule": "necesitamos cambiar su cita{when}",
    "confirm": "queremos confirmar su cita{when}",
    "notify": "tenemos un aviso sobre su cita{when}",
}


def voicemail_message(kind: str, business: str, person_name: str, original_label: str) -> str:
    """Recado corto para el buzón: quién llama, qué pasa con la cita y que devuelva la llamada."""
    when = ""
    if original_label:
        when = f" de {spoken_slot(original_label)}".replace(" de el ", " del ")
    reason = _VOICEMAIL_REASON.get(kind, "le llamamos por su cita{when}").format(when=when)
    hello = f"Hola, {person_name}." if person_name else "Hola."
    callback = "Por favor devuélvanos la llamada. Gracias."
    return f"{hello} Le llamamos de {business}: {reason}. {callback}"


SAY_NO_SLOTS = "Ya no me quedan horarios disponibles."
NEXT_NO_SLOTS = "Registra el resultado no_slot con lo que pidió la persona, despídete y cuelga."
NEXT_OFFER = "Ofrece como máximo dos a la vez. Antes de proponer una, apártala con hold_slot."
NEXT_REQUESTED_FREE = "Apártalo con hold_slot y, si lo acepta, confírmalo con confirm_slot."
NEXT_ALTERNATIVES = "Ofrece estas dos opciones. Si acepta una, apártala con hold_slot."
NEXT_HELD = "Si acepta, confírmalo con confirm_slot. Si no, ofrece otra opción."
NEXT_GOODBYE = "Despídete en una frase y cuelga con end_call."
NEXT_UNKNOWN_CODE = "Ese código no existe: usa solo códigos de las opciones que te dio el sistema."
NEXT_ALREADY_CLOSED = "El resultado de esta llamada ya quedó registrado. Despídete y cuelga."
FN_UNKNOWN_CALL = "No encontré esta llamada en el sistema."
READER_NOT_CONFIGURED = "El lector no está configurado en el servidor (falta la llave)."
VOICE_NOT_CONFIGURED = "El servicio de llamadas no está configurado."
VOICE_BUSY = "No había líneas libres para llamar."
VOICE_CALL_FAILED = "La llamada no se pudo hacer."
