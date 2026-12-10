# F2: Llamadas

> **Estado:** Pendiente.
> **Antes de empezar:** lee [forma de trabajo](../docs/70-forma-de-trabajo.md).
> Índice: [plan](PLAN.md).

## Depende de

- [F1](F1-lector.md) en verde.
- `RETELL_API_KEY`, el número de Telnyx (usuario, contraseña y número) y
  `TEST_PHONE_NUMBERS`. Sin ellos, construir y probar todo con un
  `VoiceProvider` falso que simule los eventos; la llamada real queda en
  «Falta de Bruno».

## Objetivo

Aprobar un encargo y que suenen los teléfonos de prueba: el agente
confirma, mueve o cancela, aparta y confirma horarios sin encimar a nadie,
y cada persona termina con su resultado.

## Qué se construye

1. **Horarios en la base:** consultas atómicas de apartar, confirmar,
   ofrecer y liberar en `db/repo.py`, con las pruebas de concurrencia contra
   el Postgres local de la sesión (`TEST_DATABASE_URL`, ver [la nube](../docs/65-nube.md)).
   **Esta parte primero y bien.**
   Leer: [horarios](../docs/22-horarios.md), [datos](../docs/11-datos.md).
2. **`core/limits.py`:** modo seguro, horario permitido, topes, «no
   llamar». Con pruebas.
   Leer: [seguridad y límites](../docs/50-seguridad-y-limites.md).
3. **Adaptador de voz:** `voice/base.py` (interfaz) y `voice/retell.py`
   (crear llamada, verificar firma, leer eventos y funciones, pedir una
   llamada). Revisar la documentación oficial de Retell y su SDK de Python.
   Leer: [llamadas con Retell](../docs/21-llamadas-retell.md), [arquitectura](../docs/10-arquitectura.md)
   (interfaces).
4. **Prompt y configuración del agente:** `voice/prompt.md` (copiado de la
   documentación) y `voice/setup_retell.py` (crear o actualizar LLM y
   agente, `--import-number`, `--test-call`). Elegir voz y modelo y
   anotarlos.
   Leer: [prompt del agente](../docs/23-prompt-agente.md), [llamadas con Retell](../docs/21-llamadas-retell.md).
5. **Funciones durante la llamada:** `api/retell_functions.py` con las
   cuatro funciones, identificando a la persona por `call_id`.
   Leer: [llamadas con Retell](../docs/21-llamadas-retell.md), [horarios](../docs/22-horarios.md).
6. **Webhook:** `api/retell_webhook.py` con firma, idempotencia, cierre de
   personas, liberar apartados y cerrar el encargo. `core/outcomes.py` con
   el mapeo de motivos de fin y sus pruebas.
   Leer: [llamadas con Retell](../docs/21-llamadas-retell.md), [flujo](../docs/03-flujo.md).
7. **Despachador y barrido:** `dispatcher.py`, `POST /v1/tasks/{id}/approve`
   y la tarea de barrido.
   Leer: [llamadas con Retell](../docs/21-llamadas-retell.md) («Despachador», «Barrido»),
   [API](../docs/12-api.md) (aprobar).
8. **Telnyx → Retell:** importar el número con el script y la llamada de
   prueba.
   Leer: [llamadas con Retell](../docs/21-llamadas-retell.md) («Telnyx → Retell»).

## Pruebas

- Las 8 de horarios (Postgres real).
- Límites y modo seguro; webhook con firma falsa; webhook repetido que no
  pisa un resultado; mapeo de motivos de fin.

## Criterios de terminado

| Criterio | Cómo se demuestra |
|---|---|
| Dos personas nunca quedan en el mismo horario | Pruebas de concurrencia en verde |
| Una llamada real a un número de prueba reagenda y queda `rescheduled` con su horario | Encargo de 1 persona, aprobado por API; `GET` final en la bitácora |
| Con 2 o 3 números de prueba a la vez, cada uno con un resultado distinto (mover, confirmar, no contestar), todo queda bien | Encargo real; `GET` final y eventos en la bitácora |
| Un número fuera de las listas no se llama en modo seguro | Prueba y `GET` de revisión con `not_allowed_in_safe_mode` |
| El buzón deja recado y la persona queda `voicemail` | Llamada a un número de prueba que no contesta |
| ruff y pytest en verde | Salida de los comandos |

Las pruebas que necesitan que Bruno conteste (reagendar, confirmar) se
dejan listas con el comando exacto en «Falta de Bruno», y se sigue con F3
mientras él las corre. La de buzón (no contestar) sí la puede lanzar Code
sola a un número de prueba.
