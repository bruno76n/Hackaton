# Horarios

> **Qué cubre:** cómo se ofrecen, apartan, confirman y liberan los horarios
> libres de un encargo para que dos personas nunca terminen en el mismo.
> **Se construye en:** F2.
> **Se conecta con:** [datos](11-datos.md) (tabla `slots`),
> [llamadas con Retell](21-llamadas-retell.md) (funciones),
> [lector](20-lector.md) (de dónde salen), [flujo](03-flujo.md).

## El problema

Ronda llama a varias personas al mismo tiempo. Si dos piden «el jueves a
las 5», solo una puede quedarse con él. Y mientras el agente le ofrece un
horario a alguien («¿le queda el jueves a las 5?»), ese horario no se le
puede ofrecer como seguro a otra persona.

**Es la pieza que no puede fallar.** Por eso es la única con pruebas de
concurrencia contra un Postgres real.

## Estados de un horario

```
free ──hold──► held ──confirm──► taken
  ▲              │
  └── vence o ───┘
      se libera
```

- `free`: libre.
- `held`: apartado para una persona hasta `held_until` (`HOLD_SECONDS`,
  120 por omisión). Si vence, cuenta como libre para cualquiera.
- `taken`: confirmado. Ya no se mueve.

## Reglas

1. **Solo se ofrece lo que está libre** para esa persona: `free`, `held`
   vencido, o `held` por ella misma.
2. **El agente aparta antes de proponer** un horario concreto. Si al
   apartar ya no está, el servidor responde con alternativas y el agente
   ofrece otra.
3. **Una persona tiene a lo más un horario apartado.** Al apartar uno nuevo
   con éxito, se libera el anterior.
4. **Confirmar solo funciona sobre el horario que esa persona tiene
   apartado** (aunque haya vencido, si nadie más lo tomó) o sobre uno
   libre.
5. **Al confirmar**, en la misma transacción: el horario pasa a `taken`, la
   persona a `rescheduled` con `new_slot_id`, se liberan sus otros
   apartados y se escribe el evento «Ana pasó al jueves 17, 5:00 pm».
6. **Al terminar la llamada**, se liberan los apartados de esa persona que
   no confirmó.
7. **Nunca «leer y luego escribir».** Cada cambio es un solo `UPDATE ...
   WHERE <condición> RETURNING`. Si no regresa fila, alguien más ganó.

## Consultas (en `db/repo.py`)

**Apartar** (en una transacción):

```sql
-- 1) intentar quedarse con el horario
UPDATE slots
SET status = 'held', held_by = $person, held_until = now() + make_interval(secs => $hold_seconds)
WHERE task_id = $task AND code = $code
  AND (status = 'free'
       OR (status = 'held' AND (held_until < now() OR held_by = $person)))
RETURNING *;

-- 2) solo si (1) regresó fila: soltar los demás apartados de esa persona
UPDATE slots SET status = 'free', held_by = NULL, held_until = NULL
WHERE task_id = $task AND held_by = $person AND status = 'held' AND code <> $code;
```

**Confirmar** (en una transacción):

```sql
UPDATE slots
SET status = 'taken', taken_by = $person, held_by = NULL, held_until = NULL
WHERE task_id = $task AND code = $code
  AND (status = 'free'
       OR (status = 'held' AND (held_by = $person OR held_until < now())))
RETURNING *;
-- si regresó fila: persona → rescheduled + new_slot_id (WHERE status = 'calling'),
-- soltar sus otros apartados, escribir el evento.
```

**Ofrecer** (`get_available_slots`): los primeros 3 por `starts_at` que
cumplan la regla 1, filtrados por la preferencia si se entiende. La
preferencia se interpreta con reglas simples en `core/slots.py` (nombres de
días, «hoy», «mañana», número de día, «temprano» = antes de 12, «tarde» =
12 a 19, «noche» = después de 19). Si el filtro no deja nada, se regresan
los más cercanos con el mensaje «No hay ese día; los más cercanos son…».

**Liberar vencidos** (barrido): `UPDATE slots SET status='free', held_by=NULL,
held_until=NULL WHERE status='held' AND held_until < now()`.

## Cómo lo dice el agente

El servidor regresa la etiqueta ya lista («jueves 17, 5:00 pm») y el
código (`h7`). El agente dice la etiqueta en palabras naturales («el jueves
diecisiete a las cinco de la tarde») y usa el código para apartar y
confirmar. Ver [prompt del agente](23-prompt-agente.md).

## Pruebas obligatorias (Postgres real, no SQLite)

| Caso | Qué se espera |
|---|---|
| Dos personas apartan el mismo horario al mismo tiempo (`asyncio.gather`) | Exactamente una gana |
| Persona B confirma un horario apartado por A (vigente) | Falla |
| Apartado de A vencido; B lo aparta | B gana |
| A aparta h1 y luego h2 | h1 queda libre, h2 apartado por A |
| A confirma h2 | h2 `taken`, A `rescheduled`, sin apartados sueltos |
| A confirma dos veces | La segunda no rompe nada |
| Termina la llamada de A sin confirmar | Sus apartados quedan libres |
| 10 personas compiten por 3 horarios | 3 confirmadas, ningún horario con dos dueños |

Las pruebas corren contra el Postgres local de la sesión en la nube
(`TEST_DATABASE_URL`, que `scripts/cloud-start.sh` deja listo; ver
[la nube](65-nube.md)). Nunca contra la base del demo en Neon.
