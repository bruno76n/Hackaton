# Datos

> **Qué cubre:** las tablas de Postgres, sus columnas, índices y las
> consultas que tienen que ser atómicas.
> **Se construye en:** F0 (tablas), F1 y F2 (consultas).
> **Se conecta con:** [flujo](03-flujo.md) (estados), [horarios](22-horarios.md)
> (consultas atómicas), [seguridad y límites](50-seguridad-y-limites.md).

El esquema vive en `server/app/db/schema.sql` y se aplica al arrancar con
`CREATE TABLE IF NOT EXISTS`. No hay migraciones: es un demo. Si una tabla
cambia, se agrega la columna con `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`
en el mismo archivo.

Todas las horas se guardan como `timestamptz`. La zona del negocio es
`America/Mexico_City` (`BUSINESS_TZ` en la config).

## `access_codes`

| Columna | Tipo | Nota |
|---|---|---|
| `code` | text PK | El código que se escribe en el panel |
| `label` | text | Para quién es («Bruno», «Jueces») |
| `active` | boolean | |
| `created_at` | timestamptz | |

Los códigos se cargan desde la variable `ACCESS_CODES` al arrancar
(formato en [despliegue](60-despliegue.md)). Los topes por código están en
[seguridad y límites](50-seguridad-y-limites.md).

## `tasks` (encargos)

| Columna | Tipo | Nota |
|---|---|---|
| `id` | uuid PK | |
| `access_code` | text FK | Quién lo creó |
| `source` | text | `panel` o `mcp` |
| `status` | text | Ver [flujo](03-flujo.md) |
| `included` | boolean | La casilla «Llamar» de la revisión (lo que decidió quien revisa) |
| `business_name` | text | «Consultorio de la Dra. Ana Ruiz» |
| `request_text` | text | El encargo tal como lo escribió la persona |
| `kind` | text | `confirm`, `reschedule`, `notify` u `other` |
| `goal_summary` | text | Una frase de lo que hay que lograr (la ve la persona y el agente) |
| `agent_instructions` | text | Instrucciones para el agente, en segunda persona |
| `slot_minutes` | int | Duración de cada horario libre (30 por omisión) |
| `read_notes` | jsonb | Dudas del lector para mostrar en la revisión |
| `file_name` | text | Nombre del archivo subido (el archivo no se guarda después de leerlo) |
| `approved_count` | int | Cuántas llamadas aprobó la persona |
| `created_at`, `updated_at`, `approved_at`, `finished_at` | timestamptz | |

## `people` (personas de la lista)

| Columna | Tipo | Nota |
|---|---|---|
| `id` | uuid PK | |
| `task_id` | uuid FK | |
| `position` | int | Orden en la lista |
| `name` | text | |
| `phone_raw` | text | Como venía en el archivo |
| `phone_e164` | text | Normalizado; vacío si es inválido |
| `original_at` | timestamptz null | Su cita original, si la hay |
| `note` | text | Lo que venía en la lista (motivo de la cita, etc.) |
| `status` | text | Ver [flujo](03-flujo.md) |
| `issues` | jsonb | Problemas de la fila para la revisión (`invalid_phone`, `duplicate_phone`…) |
| `requeued` | boolean | Ya regresó una vez a la cola porque Retell no tenía lugar |
| `outcome_note` | text | Lo que dijo o pidió la persona, en una frase |
| `new_slot_id` | uuid FK null | Horario nuevo si reagendó |
| `call_id` | text null | Id de la llamada en Retell |
| `ended_reason` | text null | Motivo de fin que dio Retell |
| `duration_s` | int null | |
| `summary` | text null | Resumen de la llamada |
| `recording_url` | text null | Se guarda, no se reproduce en el demo |
| `called_at`, `finished_at`, `updated_at` | timestamptz | |

Índices: `(task_id, position)`, `(task_id, status)`, único `(call_id)`
cuando no es nulo.

## `slots` (horarios libres de un encargo)

| Columna | Tipo | Nota |
|---|---|---|
| `id` | uuid PK | |
| `task_id` | uuid FK | |
| `code` | text | Código corto por encargo (`h1`, `h2`…) para que el agente de voz no repita ids largos |
| `starts_at` | timestamptz | |
| `ends_at` | timestamptz | |
| `status` | text | `free`, `held` o `taken` |
| `held_by` | uuid FK null | Persona que lo tiene apartado |
| `held_until` | timestamptz null | Vence el apartado |
| `taken_by` | uuid FK null | Persona que lo confirmó |

Índices únicos `(task_id, starts_at)` y `(task_id, code)`. Las consultas que lo tocan están en
[horarios](22-horarios.md) y **siempre** son una sola sentencia `UPDATE ...
WHERE ... RETURNING`, nunca «leer y luego escribir».

## `events` (línea en vivo)

| Columna | Tipo | Nota |
|---|---|---|
| `id` | bigserial PK | Sirve de cursor para el sondeo |
| `task_id` | uuid FK | |
| `person_id` | uuid null | |
| `kind` | text | `call_started`, `outcome`, `slot_taken`, `voicemail`, `no_answer`, `failed`, `task_done`… |
| `text` | text | Texto listo para mostrarse, en español |
| `created_at` | timestamptz | |

## `do_not_call`

| Columna | Tipo | Nota |
|---|---|---|
| `phone_e164` | text PK | Número que pidió que no le llamen |
| `created_at` | timestamptz | |

Ver [seguridad y límites](50-seguridad-y-limites.md).

## `calls_log`

| Columna | Tipo | Nota |
|---|---|---|
| `id` | bigserial PK | |
| `call_id` | text | |
| `event` | text | Tipo de evento de Retell |
| `task_id` | uuid FK null | Para borrarlo junto con el encargo |
| `payload` | jsonb | El cuerpo completo, para depurar |
| `received_at` | timestamptz | |

Se usa solo para depurar y para que los webhooks repetidos no hagan daño
(si el mismo `call_id` + `event` ya llegó, se ignora).

## Consultas que tienen que ser atómicas

1. **Tomar a la siguiente persona** (despachador):

   ```sql
   UPDATE people SET status = 'calling', called_at = now()
   WHERE id = (
     SELECT id FROM people
     WHERE task_id = $1 AND status = 'queued'
     ORDER BY position
     FOR UPDATE SKIP LOCKED
     LIMIT 1
   )
   RETURNING *;
   ```

2. **Apartar, confirmar y liberar horarios:** ver [horarios](22-horarios.md).

3. **Cerrar a una persona una sola vez:** el `UPDATE` que pone un estado
   final lleva `WHERE status IN ('queued','calling')` para que un segundo
   aviso no lo pise. Si el agente ya registró resultado, el webhook solo
   actualiza `summary`, `duration_s`, `ended_reason` y `recording_url`.

4. **Cerrar el encargo:** después de cada cierre de persona, si ya no hay
   personas en `queued` ni `calling`, el encargo pasa a `done` (con
   `WHERE status = 'calling'`) y se escribe el evento `task_done`.

## Datos personales

Ver [seguridad y límites](50-seguridad-y-limites.md): el archivo subido se
borra después de leerlo, y los encargos se borran solos a los 7 días.
