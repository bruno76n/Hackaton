-- Esquema de Ronda. Se aplica al arrancar el servidor y es idempotente.
-- No hay migraciones (es un demo): si una tabla cambia, se agrega la columna con
-- ALTER TABLE ... ADD COLUMN IF NOT EXISTS aquí mismo. Detalle en docs/11-datos.md.

CREATE TABLE IF NOT EXISTS access_codes (
    code        text PRIMARY KEY,
    label       text NOT NULL,
    active      boolean NOT NULL DEFAULT true,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS tasks (
    id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    access_code         text NOT NULL REFERENCES access_codes(code),
    source              text NOT NULL DEFAULT 'panel',
    status              text NOT NULL DEFAULT 'reading',
    business_name       text NOT NULL DEFAULT '',
    request_text        text NOT NULL DEFAULT '',
    kind                text NOT NULL DEFAULT 'other',
    goal_summary        text NOT NULL DEFAULT '',
    agent_instructions  text NOT NULL DEFAULT '',
    slot_minutes        int NOT NULL DEFAULT 30,
    read_notes          jsonb NOT NULL DEFAULT '[]'::jsonb,
    file_name           text,
    approved_count      int,
    created_at          timestamptz NOT NULL DEFAULT now(),
    updated_at          timestamptz NOT NULL DEFAULT now(),
    approved_at         timestamptz,
    finished_at         timestamptz
);
CREATE INDEX IF NOT EXISTS tasks_code_created ON tasks (access_code, created_at DESC);
CREATE INDEX IF NOT EXISTS tasks_status ON tasks (status);

CREATE TABLE IF NOT EXISTS slots (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id     uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    code        text NOT NULL,
    starts_at   timestamptz NOT NULL,
    ends_at     timestamptz NOT NULL,
    status      text NOT NULL DEFAULT 'free',
    held_by     uuid,
    held_until  timestamptz,
    taken_by    uuid
);
CREATE UNIQUE INDEX IF NOT EXISTS slots_task_starts ON slots (task_id, starts_at);
CREATE UNIQUE INDEX IF NOT EXISTS slots_task_code ON slots (task_id, code);

CREATE TABLE IF NOT EXISTS people (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id       uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    position      int NOT NULL,
    name          text NOT NULL DEFAULT '',
    phone_raw     text NOT NULL DEFAULT '',
    phone_e164    text NOT NULL DEFAULT '',
    original_at   timestamptz,
    note          text NOT NULL DEFAULT '',
    status        text NOT NULL DEFAULT 'queued',
    included      boolean NOT NULL DEFAULT true,
    issues        jsonb NOT NULL DEFAULT '[]'::jsonb,
    outcome_note  text NOT NULL DEFAULT '',
    new_slot_id   uuid REFERENCES slots(id) ON DELETE SET NULL,
    call_id       text,
    ended_reason  text,
    duration_s    int,
    summary       text,
    recording_url text,
    requeued      boolean NOT NULL DEFAULT false,
    called_at     timestamptz,
    finished_at   timestamptz,
    updated_at    timestamptz NOT NULL DEFAULT now()
);
-- Cuándo contestó (Retell manda call_started solo si la llamada conecta).
ALTER TABLE people ADD COLUMN IF NOT EXISTS call_started_at timestamptz;
CREATE INDEX IF NOT EXISTS people_task_position ON people (task_id, position);
CREATE INDEX IF NOT EXISTS people_task_status ON people (task_id, status);
CREATE UNIQUE INDEX IF NOT EXISTS people_call_id ON people (call_id) WHERE call_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS events (
    id          bigserial PRIMARY KEY,
    task_id     uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    person_id   uuid,
    kind        text NOT NULL,
    text        text NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS events_task_id ON events (task_id, id);

CREATE TABLE IF NOT EXISTS do_not_call (
    phone_e164  text PRIMARY KEY,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS calls_log (
    id           bigserial PRIMARY KEY,
    call_id      text NOT NULL,
    event        text NOT NULL,
    task_id      uuid REFERENCES tasks(id) ON DELETE CASCADE,
    payload      jsonb NOT NULL,
    received_at  timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS calls_log_call_event ON calls_log (call_id, event);
