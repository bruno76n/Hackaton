# Seguridad y límites

> **Qué cubre:** el modo seguro del demo, los códigos de acceso, los topes,
> el horario de llamadas, la lista de «no llamar», las firmas y los datos
> personales.
> **Se construye en:** F0 (acceso, CORS), F2 (modo seguro, topes, horario,
> firmas), F4 (limpieza de datos).
> **Se conecta con:** [API](12-api.md), [llamadas con Retell](21-llamadas-retell.md),
> [datos](11-datos.md), [despliegue](60-despliegue.md).

Ronda hace llamadas reales que cuestan dinero y llegan a personas reales.
Estas reglas están en código (`core/limits.py` y `config.py`), no solo en
este documento, y tienen pruebas.

## Modo seguro (`DEMO_SAFE_MODE`, encendido por omisión)

- Solo se llama a números que estén en `TEST_PHONE_NUMBERS` (los de Bruno)
  o en `ALLOWED_DEMO_NUMBERS` (los de las personas que aceptaron participar
  en el video). Ambas son listas en E.164 separadas por comas.
- Cualquier otro número queda `excluded` con el problema
  `not_allowed_in_safe_mode`, que el panel muestra en la revisión.
- Se queda encendido durante el hackathon. Apagarlo es decisión de Bruno,
  nunca de Code.
- **Claude Code**, mientras construye, solo llama a `TEST_PHONE_NUMBERS`,
  máximo 10 llamadas por sesión, y anota cada una en la bitácora.

## Códigos de acceso

- `ACCESS_CODES="bruno:CODIGO1,jueces:CODIGO2"` (etiqueta:código). Se
  cargan al arrancar en `access_codes`.
- Los códigos son largos y aleatorios (al menos 12 caracteres). No son
  llaves de API: solo dejan usar el demo con sus topes.
- Cada encargo pertenece al código que lo creó.

## Topes (en `config.py`, con estos valores por omisión)

| Variable | Valor | Qué limita |
|---|---|---|
| `MAX_PEOPLE_PER_TASK` | 20 | Personas por encargo |
| `MAX_TASKS_PER_CODE_PER_DAY` | 10 | Encargos aprobados por código al día |
| `MAX_CALLS_PER_DAY` | 150 | Llamadas en todo el servidor al día |
| `MAX_CONCURRENT_CALLS` | 5 | Llamadas a la vez por encargo |
| `MAX_CONCURRENT_CALLS_GLOBAL` | 10 | Llamadas a la vez en todo el servidor (no pasar el límite del plan de Retell) |
| `MAX_SLOTS_PER_TASK` | 40 | Horarios libres por encargo |
| `MAX_UPLOAD_MB` | 10 | Tamaño del archivo |
| `HOLD_SECONDS` | 120 | Duración de un horario apartado |

Duración máxima de cada llamada: 3 minutos (en el agente de Retell).

## Horario de llamadas

- `CALLING_HOURS="08:00-21:00"` en la hora de `BUSINESS_TZ`
  (`America/Mexico_City`). Fuera de ese horario, aprobar responde
  `outside_hours` y el despachador no lanza llamadas.
- Para grabar el video de noche, Bruno puede cambiarlo en Railway. Code no
  lo cambia.

## Números permitidos

- Solo México (`+52`, 10 dígitos después) y Estados Unidos o Canadá (`+1`,
  10 dígitos).
- Cualquier número más corto (911, 089, etc.) es inválido por definición.

## «No llamar»

- Si alguien pide que no le llamen (`do_not_call`), su número se guarda en
  la tabla `do_not_call` (`phone_e164` PK, `created_at`).
- Antes de cada llamada se revisa; si está, la persona queda `excluded`
  con el texto «Pidió que no le llamen».

## Firmas

- Webhook de Retell: verificar la firma con el SDK oficial. Sin firma
  válida, `401`.
- Funciones de Retell: verificar firma si Retell la manda; si no, exigir
  `?k=FUNCTIONS_SECRET` en la URL.
- Nunca registrar en los logs llaves, códigos de acceso completos ni
  transcripciones.

## Datos personales

- El archivo subido se borra después de leerlo.
- El barrido borra una vez al día los encargos (con sus personas, horarios,
  eventos y `calls_log`) de más de 7 días.
- Las personas que contesten en el video son conocidos de Bruno que
  aceptaron participar. Para un producto real habría que avisar de la
  grabación y cumplir con avisos de privacidad (ver [para después](90-para-despues.md)).
