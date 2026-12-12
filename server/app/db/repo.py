"""Consultas a Postgres. Sabe de SQL y nada de HTTP.

Las consultas que cambian estados o horarios son una sola sentencia
`UPDATE ... WHERE <condición> RETURNING` (nunca «leer y luego escribir»), para que
dos llamadas al mismo tiempo no se pisen. Si no regresa fila, alguien más ganó o el
estado ya no lo permite. Ver docs/11-datos.md y docs/22-horarios.md.
"""

from datetime import datetime
from uuid import UUID

from psycopg import AsyncConnection, Rollback
from psycopg.types.json import Jsonb

from app.core import messages
from app.core.review import ReviewedPerson
from app.db.pool import get_pool

Row = dict


class NotEditable(Exception):
    """El encargo ya no está en un estado que permita ese cambio."""


async def _one(sql: str, params: tuple = ()) -> Row | None:
    async with get_pool().connection() as conn:
        cur = await conn.execute(sql, params)
        return await cur.fetchone()


async def _all(sql: str, params: tuple = ()) -> list[Row]:
    async with get_pool().connection() as conn:
        cur = await conn.execute(sql, params)
        return await cur.fetchall()


# ---------- Códigos de acceso ----------


async def sync_access_codes(pairs: list[tuple[str, str]]) -> None:
    """Carga los códigos de ACCESS_CODES. Los que ya no están quedan inactivos."""
    async with get_pool().connection() as conn, conn.transaction():
        await conn.execute("UPDATE access_codes SET active = false")
        for label, code in pairs:
            await conn.execute(
                """INSERT INTO access_codes (code, label, active) VALUES (%s, %s, true)
                   ON CONFLICT (code) DO UPDATE SET label = EXCLUDED.label, active = true""",
                (code, label),
            )


async def get_active_code_label(code: str) -> str | None:
    row = await _one("SELECT label FROM access_codes WHERE code = %s AND active", (code,))
    return row["label"] if row else None


# ---------- Encargos ----------


async def create_task(
    *, code: str, source: str, business_name: str, request_text: str, file_name: str | None
) -> UUID:
    row = await _one(
        """INSERT INTO tasks (access_code, source, business_name, request_text, file_name)
           VALUES (%s, %s, %s, %s, %s) RETURNING id""",
        (code, source, business_name, request_text, file_name),
    )
    return row["id"]


async def get_task(task_id: UUID, code: str | None = None) -> Row | None:
    if code is None:
        return await _one("SELECT * FROM tasks WHERE id = %s", (task_id,))
    return await _one("SELECT * FROM tasks WHERE id = %s AND access_code = %s", (task_id, code))


async def list_tasks(code: str, limit: int = 10) -> list[Row]:
    return await _all(
        """SELECT t.*, COALESCE(c.counts, '{}'::jsonb) AS counts
           FROM tasks t
           LEFT JOIN LATERAL (
             SELECT jsonb_object_agg(status, n) AS counts
             FROM (SELECT status, count(*) AS n FROM people WHERE task_id = t.id
                   GROUP BY status) s
           ) c ON true
           WHERE t.access_code = %s ORDER BY t.created_at DESC LIMIT %s""",
        (code, limit),
    )


async def save_read_result(
    task_id: UUID,
    *,
    kind: str,
    goal_summary: str,
    agent_instructions: str,
    slot_minutes: int,
    notes: list[str],
    people: list[ReviewedPerson],
    slots: list[tuple[datetime, datetime]],
) -> bool:
    """Guarda lo leído y pasa el encargo de `reading` a `review`, en una transacción."""
    async with get_pool().connection() as conn, conn.transaction():
        cur = await conn.execute(
            """UPDATE tasks SET status = 'review', kind = %s, goal_summary = %s,
                 agent_instructions = %s, slot_minutes = %s, read_notes = %s, updated_at = now()
               WHERE id = %s AND status = 'reading' RETURNING id""",
            (kind, goal_summary, agent_instructions, slot_minutes, Jsonb(notes), task_id),
        )
        if await cur.fetchone() is None:
            return False
        await _insert_people(conn, task_id, people, keep_ids={})
        await _insert_slots(conn, task_id, slots)
    return True


async def mark_read_failed(task_id: UUID, notes: list[str]) -> None:
    await _one(
        """UPDATE tasks SET status = 'read_failed', read_notes = %s, updated_at = now()
           WHERE id = %s AND status = 'reading' RETURNING id""",
        (Jsonb(notes), task_id),
    )


async def update_task_fields(task_id: UUID, fields: dict) -> bool:
    """Solo en `review`. `fields` trae columnas permitidas ya validadas por la API."""
    allowed = {"business_name", "goal_summary", "agent_instructions", "slot_minutes"}
    names = [name for name in fields if name in allowed]
    if not names:
        row = await _one("SELECT 1 FROM tasks WHERE id = %s AND status = 'review'", (task_id,))
        return row is not None
    sets = ", ".join(f"{name} = %s" for name in names)
    row = await _one(
        f"UPDATE tasks SET {sets}, updated_at = now() "
        "WHERE id = %s AND status = 'review' RETURNING id",
        (*[fields[name] for name in names], task_id),
    )
    return row is not None


async def _lock_task_in_review(conn: AsyncConnection, task_id: UUID) -> None:
    cur = await conn.execute(
        "SELECT id FROM tasks WHERE id = %s AND status = 'review' FOR UPDATE", (task_id,)
    )
    if await cur.fetchone() is None:
        raise NotEditable


async def replace_people(task_id: UUID, people: list[ReviewedPerson], ids: list[UUID | None]):
    """Reemplaza la lista completa (solo en `review`). Conserva los ids que ya eran suyos."""
    async with get_pool().connection() as conn, conn.transaction():
        await _lock_task_in_review(conn, task_id)
        cur = await conn.execute("DELETE FROM people WHERE task_id = %s RETURNING id", (task_id,))
        own = {row["id"] for row in await cur.fetchall()}
        keep = {index: pid for index, pid in enumerate(ids) if pid in own}
        await _insert_people(conn, task_id, people, keep_ids=keep)
        await conn.execute("UPDATE tasks SET updated_at = now() WHERE id = %s", (task_id,))


async def replace_slots(task_id: UUID, slots: list[tuple[datetime, datetime]]) -> None:
    async with get_pool().connection() as conn, conn.transaction():
        await _lock_task_in_review(conn, task_id)
        await conn.execute("DELETE FROM slots WHERE task_id = %s", (task_id,))
        await _insert_slots(conn, task_id, slots)
        await conn.execute("UPDATE tasks SET updated_at = now() WHERE id = %s", (task_id,))


async def _insert_people(
    conn: AsyncConnection, task_id: UUID, people: list[ReviewedPerson], keep_ids: dict
) -> None:
    for index, p in enumerate(people):
        await conn.execute(
            """INSERT INTO people (id, task_id, position, name, phone_raw, phone_e164,
                 original_at, note, status, included, issues)
               VALUES (COALESCE(%s, gen_random_uuid()), %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (
                keep_ids.get(index), task_id, p.position, p.name, p.phone_raw, p.phone_e164,
                p.original_at, p.note, p.status, p.included, Jsonb(p.issues),
            ),
        )  # fmt: skip


async def _insert_slots(
    conn: AsyncConnection, task_id: UUID, slots: list[tuple[datetime, datetime]]
) -> None:
    for index, (start, end) in enumerate(sorted(slots), start=1):
        await conn.execute(
            "INSERT INTO slots (task_id, code, starts_at, ends_at) VALUES (%s, %s, %s, %s)",
            (task_id, f"h{index}", start, end),
        )


async def get_people(task_id: UUID) -> list[Row]:
    return await _all("SELECT * FROM people WHERE task_id = %s ORDER BY position", (task_id,))


async def get_slots(task_id: UUID) -> list[Row]:
    return await _all("SELECT * FROM slots WHERE task_id = %s ORDER BY starts_at", (task_id,))


async def count_people_by_status(task_id: UUID) -> dict[str, int]:
    rows = await _all(
        "SELECT status, count(*) AS n FROM people WHERE task_id = %s GROUP BY status", (task_id,)
    )
    return {row["status"]: row["n"] for row in rows}


# ---------- Eventos ----------


async def add_event(
    task_id: UUID, kind: str, text: str, person_id: UUID | None = None, conn=None
) -> None:
    sql = "INSERT INTO events (task_id, person_id, kind, text) VALUES (%s, %s, %s, %s)"
    if conn is not None:
        await conn.execute(sql, (task_id, person_id, kind, text))
        return
    async with get_pool().connection() as own:
        await own.execute(sql, (task_id, person_id, kind, text))


async def get_events(task_id: UUID, after: int = 0) -> list[Row]:
    return await _all(
        "SELECT * FROM events WHERE task_id = %s AND id > %s ORDER BY id LIMIT 200",
        (task_id, after),
    )


# ---------- «No llamar» ----------


async def do_not_call_among(numbers: list[str]) -> set[str]:
    if not numbers:
        return set()
    rows = await _all(
        "SELECT phone_e164 FROM do_not_call WHERE phone_e164 = ANY(%s)", (list(numbers),)
    )
    return {row["phone_e164"] for row in rows}


async def add_do_not_call(phone_e164: str) -> None:
    if phone_e164:
        await _one(
            "INSERT INTO do_not_call (phone_e164) VALUES (%s) ON CONFLICT DO NOTHING RETURNING 1",
            (phone_e164,),
        )


# ---------- Aprobar, cancelar y cerrar ----------


async def count_tasks_approved_since(code: str, since: datetime) -> int:
    row = await _one(
        "SELECT count(*) AS n FROM tasks WHERE access_code = %s AND approved_at >= %s",
        (code, since),
    )
    return row["n"]


async def count_calls_since(since: datetime) -> int:
    row = await _one("SELECT count(*) AS n FROM people WHERE called_at >= %s", (since,))
    return row["n"]


async def start_calling(task_id: UUID, approved_count: int) -> bool:
    row = await _one(
        """UPDATE tasks SET status = 'calling', approved_count = %s, approved_at = now(),
             updated_at = now()
           WHERE id = %s AND status = 'review' RETURNING id""",
        (approved_count, task_id),
    )
    return row is not None


async def cancel_task(task_id: UUID) -> bool:
    """`review` o `calling` → `cancelled`. Las pendientes ya no salen; las en curso siguen."""
    async with get_pool().connection() as conn, conn.transaction():
        cur = await conn.execute(
            """UPDATE tasks SET status = 'cancelled', updated_at = now(), finished_at = now()
               WHERE id = %s AND status IN ('review', 'calling') RETURNING id""",
            (task_id,),
        )
        if await cur.fetchone() is None:
            return False
        await conn.execute(
            """UPDATE people SET status = 'excluded', outcome_note = %s, updated_at = now()
               WHERE task_id = %s AND status = 'queued'""",
            (messages.EXCLUDED_STOPPED, task_id),
        )
    return True


async def finish_task_if_done(task_id: UUID) -> bool:
    """`calling` → `done` cuando ya nadie está en cola ni en llamada."""
    row = await _one(
        """UPDATE tasks SET status = 'done', finished_at = now(), updated_at = now()
           WHERE id = %s AND status = 'calling'
             AND NOT EXISTS (SELECT 1 FROM people WHERE task_id = %s
                             AND status IN ('queued', 'calling'))
           RETURNING id""",
        (task_id, task_id),
    )
    return row is not None


# ---------- Despachador ----------


async def count_calling(task_id: UUID | None = None) -> int:
    if task_id is None:
        row = await _one("SELECT count(*) AS n FROM people WHERE status = 'calling'")
    else:
        row = await _one(
            "SELECT count(*) AS n FROM people WHERE task_id = %s AND status = 'calling'",
            (task_id,),
        )
    return row["n"]


async def take_next_queued(task_id: UUID) -> Row | None:
    """Toma a la siguiente persona en cola y la pasa a `calling` (atómico)."""
    return await _one(
        """UPDATE people SET status = 'calling', called_at = now(), updated_at = now()
           WHERE id = (
             SELECT p.id FROM people p JOIN tasks t ON t.id = p.task_id
             WHERE p.task_id = %s AND p.status = 'queued' AND t.status = 'calling'
             ORDER BY p.position
             FOR UPDATE OF p SKIP LOCKED
             LIMIT 1
           )
           RETURNING *""",
        (task_id,),
    )


async def set_call_id(person_id: UUID, call_id: str) -> None:
    await _one(
        "UPDATE people SET call_id = %s, updated_at = now() WHERE id = %s RETURNING id",
        (call_id, person_id),
    )


async def requeue_once(person_id: UUID) -> bool:
    """`calling` → `queued` una sola vez (Retell no tenía lugar)."""
    row = await _one(
        """UPDATE people SET status = 'queued', requeued = true, call_id = NULL,
             called_at = NULL, call_started_at = NULL, updated_at = now()
           WHERE id = %s AND status = 'calling' AND NOT requeued RETURNING id""",
        (person_id,),
    )
    return row is not None


async def close_person(
    person_id: UUID, status: str, outcome_note: str = "", conn=None
) -> Row | None:
    """Pone un estado final una sola vez: si ya tenía uno, no hace nada y regresa None."""
    sql = """UPDATE people SET status = %s,
               outcome_note = CASE WHEN %s <> '' THEN %s ELSE outcome_note END,
               finished_at = now(), updated_at = now()
             WHERE id = %s AND status IN ('queued', 'calling') RETURNING *"""
    params = (status, outcome_note, outcome_note, person_id)
    if conn is not None:
        cur = await conn.execute(sql, params)
        return await cur.fetchone()
    return await _one(sql, params)


async def exclude_person(person_id: UUID, note: str) -> Row | None:
    return await _one(
        """UPDATE people SET status = 'excluded', outcome_note = %s, updated_at = now()
           WHERE id = %s AND status IN ('queued', 'calling') RETURNING *""",
        (note, person_id),
    )


async def mark_answered(person_id: UUID, call_id: str) -> bool:
    """Guarda cuándo contestó, solo la primera vez y solo si esa llamada sigue en curso
    (un call_started que llega tarde, tras el call_ended, no cuenta). True si se guardó."""
    row = await _one(
        """UPDATE people SET call_started_at = now(), updated_at = now()
           WHERE id = %s AND call_id = %s AND status = 'calling'
             AND call_started_at IS NULL RETURNING id""",
        (person_id, call_id),
    )
    return row is not None


async def person_by_call_id(call_id: str) -> Row | None:
    return await _one("SELECT * FROM people WHERE call_id = %s", (call_id,))


async def get_person(person_id: UUID) -> Row | None:
    return await _one("SELECT * FROM people WHERE id = %s", (person_id,))


async def save_call_details(
    person_id: UUID,
    *,
    ended_reason: str | None = None,
    duration_s: int | None = None,
    recording_url: str | None = None,
    summary: str | None = None,
) -> None:
    """Agrega datos de la llamada sin tocar el estado (el webhook nunca pisa resultados)."""
    await _one(
        """UPDATE people SET
             ended_reason = COALESCE(%s, ended_reason),
             duration_s = COALESCE(%s, duration_s),
             recording_url = COALESCE(%s, recording_url),
             summary = COALESCE(%s, summary),
             updated_at = now()
           WHERE id = %s RETURNING id""",
        (ended_reason, duration_s, recording_url, summary, person_id),
    )


async def log_call_event(call_id: str, event: str, task_id: UUID | None, payload: dict) -> bool:
    """Guarda el aviso. Regresa False si ese `call_id` + evento ya había llegado."""
    row = await _one(
        """INSERT INTO calls_log (call_id, event, task_id, payload) VALUES (%s, %s, %s, %s)
           ON CONFLICT (call_id, event) DO NOTHING RETURNING id""",
        (call_id, event, task_id, Jsonb(payload)),
    )
    return row is not None


async def stale_calls(older_than_s: int) -> list[Row]:
    return await _all(
        """SELECT * FROM people WHERE status = 'calling'
           AND called_at < now() - make_interval(secs => %s)""",
        (older_than_s,),
    )


async def task_ids_calling() -> list[UUID]:
    rows = await _all("SELECT id FROM tasks WHERE status = 'calling' ORDER BY approved_at")
    return [row["id"] for row in rows]


async def purge_old_tasks(days: int) -> int:
    row = await _one(
        """WITH gone AS (DELETE FROM tasks WHERE created_at < now() - make_interval(days => %s)
                         RETURNING id)
           SELECT count(*) AS n FROM gone""",
        (days,),
    )
    return row["n"]


# ---------- Horarios (ver docs/22-horarios.md) ----------


async def available_slots(task_id: UUID, person_id: UUID) -> list[Row]:
    """Libres para esta persona: `free`, `held` vencido o `held` por ella misma."""
    return await _all(
        """SELECT * FROM slots WHERE task_id = %s
             AND (status = 'free'
                  OR (status = 'held' AND (held_until < now() OR held_by = %s)))
           ORDER BY starts_at""",
        (task_id, person_id),
    )


async def slot_by_code(task_id: UUID, code: str) -> Row | None:
    return await _one("SELECT * FROM slots WHERE task_id = %s AND code = %s", (task_id, code))


async def slot_by_id(slot_id: UUID) -> Row | None:
    return await _one("SELECT * FROM slots WHERE id = %s", (slot_id,))


async def hold_slot(task_id: UUID, person_id: UUID, code: str, hold_seconds: int) -> Row | None:
    """Aparta el horario para la persona y suelta sus otros apartados. None si no se pudo."""
    async with get_pool().connection() as conn, conn.transaction():
        cur = await conn.execute(
            """UPDATE slots SET status = 'held', held_by = %s,
                 held_until = now() + make_interval(secs => %s)
               WHERE task_id = %s AND code = %s
                 AND (status = 'free'
                      OR (status = 'held' AND (held_until < now() OR held_by = %s)))
               RETURNING *""",
            (person_id, hold_seconds, task_id, code, person_id),
        )
        slot = await cur.fetchone()
        if slot is None:
            return None
        await conn.execute(
            """UPDATE slots SET status = 'free', held_by = NULL, held_until = NULL
               WHERE task_id = %s AND held_by = %s AND status = 'held' AND code <> %s""",
            (task_id, person_id, code),
        )
    return slot


async def confirm_slot(task_id: UUID, person_id: UUID, code: str, event_text: str) -> Row | None:
    """Confirma el horario: horario `taken`, persona `rescheduled`, evento. Todo o nada.

    Regresa el horario confirmado, o None si ya no estaba libre para esta persona o si
    la persona ya no está en llamada.
    """
    confirmed = None
    async with get_pool().connection() as conn, conn.transaction():
        cur = await conn.execute(
            """UPDATE slots SET status = 'taken', taken_by = %s, held_by = NULL, held_until = NULL
               WHERE task_id = %s AND code = %s
                 AND (status = 'free'
                      OR (status = 'held' AND (held_by = %s OR held_until < now())))
               RETURNING *""",
            (person_id, task_id, code, person_id),
        )
        slot = await cur.fetchone()
        if slot is None:
            return None
        cur = await conn.execute(
            """UPDATE people SET status = 'rescheduled', new_slot_id = %s,
                 finished_at = now(), updated_at = now()
               WHERE id = %s AND status = 'calling' RETURNING id""",
            (slot["id"], person_id),
        )
        if await cur.fetchone() is None:
            raise Rollback  # la persona ya tenía resultado: el horario no se toma
        await conn.execute(
            """UPDATE slots SET status = 'free', held_by = NULL, held_until = NULL
               WHERE task_id = %s AND held_by = %s AND status = 'held'""",
            (task_id, person_id),
        )
        await add_event(task_id, "slot_taken", event_text, person_id, conn=conn)
        confirmed = slot
    return confirmed


async def release_holds(person_id: UUID) -> None:
    await _one(
        """UPDATE slots SET status = 'free', held_by = NULL, held_until = NULL
           WHERE held_by = %s AND status = 'held' RETURNING id""",
        (person_id,),
    )


async def release_expired_holds() -> None:
    await _one(
        """UPDATE slots SET status = 'free', held_by = NULL, held_until = NULL
           WHERE status = 'held' AND held_until < now() RETURNING id"""
    )
