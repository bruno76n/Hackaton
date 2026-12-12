# Llamadas con Retell

> **Qué cubre:** cómo se configura el agente en Retell, cómo se lanza cada
> llamada, las funciones que el agente usa a mitad de la llamada, el buzón
> de voz, los webhooks, el despachador y la conexión con Telnyx.
> **Se construye en:** F2.
> **Se conecta con:** [horarios](22-horarios.md), [prompt del agente](23-prompt-agente.md),
> [flujo](03-flujo.md), [datos](11-datos.md), [seguridad y límites](50-seguridad-y-limites.md),
> [despliegue](60-despliegue.md).

**Regla:** todo lo que diga este documento sobre nombres de campos, eventos
y motivos de fin de Retell se verifica en la documentación oficial antes de
programarlo (`referencias/enlaces-oficiales.md`). Si algo no coincide, gana
la documentación y se anota en la bitácora.

## Un solo agente para todos los encargos

- Un Retell LLM (prompt único) y un agente, creados por código con
  `server/app/voice/setup_retell.py`. No se configura a mano en el tablero.
- El script es idempotente: si `RETELL_AGENT_ID` y `RETELL_LLM_ID` existen,
  actualiza; si no, crea e imprime los ids para ponerlos en las variables
  de entorno.
- Lo que cambia por persona viaja en **variables dinámicas** al crear la
  llamada (Retell solo acepta valores de texto):

| Variable | Ejemplo |
|---|---|
| `business_name` | Consultorio de la Dra. Ana Ruiz |
| `person_name` | Ana López |
| `original_label` | hoy, 10:00 am (vacío si no hay cita) |
| `kind` | reschedule |
| `goal_summary` | Mover las citas de hoy al jueves o viernes en la tarde |
| `agent_instructions` | El texto del lector, editado en la revisión |
| `today_label` | jueves 10 de diciembre |

- `metadata` de la llamada: `{"task_id": "...", "person_id": "..."}`.
  Además, el servidor guarda `call_id` en la persona al crear la llamada.

## Configuración del agente

Ajustar con lo que permita la documentación; valores pensados:

| Ajuste | Valor |
|---|---|
| Idioma | Español (el código que Retell use para español latino o México) |
| Voz | Cálida, latina, natural. Code lista las voces de Retell, elige una y la anota en la bitácora. Se puede cambiar con `RETELL_VOICE_ID` |
| Modelo del LLM de Retell | Uno rápido, con buen español y buen uso de funciones, de los que ofrece Retell. Se anota en la bitácora |
| Quién habla primero | El agente |
| Duración máxima | 3 minutos |
| Colgar tras silencio | 20 segundos |
| Detección de buzón | Encendida, dejar mensaje fijo (abajo) |
| Webhook del agente | `https://<host>/retell/webhook` |
| Funciones | Las de la tabla de abajo, más la de colgar (`end_call`) |

**Mensaje de buzón:** `{{voicemail_message}}`, una variable que el servidor
arma en cada llamada según el encargo (`messages.voicemail_message`): quién
llama, qué pasa con la cita y que devuelva la llamada. Por ejemplo:
> Hola, Ana López. Le llamamos de Consultorio de la Dra. Ana Ruiz: necesitamos
> cambiar su cita de hoy a las 10:00 am. Por favor devuélvanos la llamada. Gracias.

## Funciones durante la llamada

Retell manda un `POST` a la URL de cada función con los argumentos y los
datos de la llamada, y espera la respuesta antes de seguir hablando. El
servidor **identifica a la persona por el `call_id`** que viene en el
cuerpo (nunca confía en ids que diga el modelo para saber quién es).

URL: `https://<host>/retell/functions/{name}`. Tiempo máximo de respuesta
configurado en Retell: unos 8 segundos; el servidor debe contestar en menos
de 1. Sin «hablar mientras se ejecuta» (son instantáneas).

| Función | Argumentos | Qué hace | Respuesta |
|---|---|---|---|
| `get_available_slots` | `preference` (texto, opcional: «el viernes», «temprano»), `time` (opcional, la hora exacta que pidió: `16:00`), `latest_first` (opcional, «lo más tarde que tenga») | Hasta 3 horarios libres, filtrados por la preferencia. Con `time`: si ese horario está libre lo regresa; si lo apartó o tomó otra persona, regresa los dos libres más cercanos | `{"slots": [{"code": "h7", "label": "jueves 17, 5:00 pm"}], "say": "Tengo libre …", "next": "…"}` |
| `hold_slot` | `slot_code` | Aparta el horario para esta persona (ver [horarios](22-horarios.md)) | `{"ok": true, "code", "label", "say": "¿Le queda el jueves 17 a las 4:30 pm?", "next"}` o `{"ok": false, "say": "Ese horario ya no está disponible. Los más cercanos libres son …", "alternatives": [...], "next"}` |
| `confirm_slot` | `slot_code` | Confirma el horario apartado; la persona queda `rescheduled` | `{"ok": true, "label", "say": "Listo, su cita queda …", "next"}` o `{"ok": false, "say", "alternatives", "next"}` |
| `record_outcome` | `outcome` (`confirmed`, `cancelled`, `notified`, `no_slot`, `wrong_person`, `do_not_call`, `other`), `note` (texto corto) | Cierra a la persona con ese resultado (salvo `rescheduled`, que lo cierra `confirm_slot`) | `{"ok": true, "next": "Despídete…"}` |

`say` es lo que el agente le dice a la persona (español natural, sin códigos);
`next` es qué hacer después y no se lee en voz alta. Los textos viven en
`core/messages.py`.

**Eventos por persona** (con `person_id`, para la fila de «En vivo»; sin el
nombre, porque la fila ya lo tiene, salvo «Contestó {nombre}», que el panel
para agentes busca así): «Llamando…», «Contestó Ana López», «Le ofrecimos
jue 17, 4:00 pm y jue 17, 4:30 pm», «Pidió jue 17, 4:00 pm, que ya estaba
apartado», «Apartó jue 17, 4:30 pm», «Movió su cita a jue 17, 4:30 pm»,
«Canceló su cita», «Contestó el buzón; le dejamos recado», «No contestó».

Los horarios llevan un código corto por encargo (`h1`, `h2`…) para que el
modelo no tenga que repetir ids largos. Ver `slots.code` en [datos](11-datos.md).

**Seguridad de las funciones:** Retell sí las firma (`X-Retell-Signature`,
según «Custom function» en la documentación oficial). El servidor exige las dos
cosas: la firma válida y el secreto `?k=FUNCTIONS_SECRET`, que va en
`query_params` de cada función (campo oficial de la herramienta `custom`).

## Lanzar una llamada

`voice/retell.py` → `start_call()` usa Crear llamada telefónica del SDK
oficial con `from_number = RETELL_FROM_NUMBER`, `to_number`, las variables
y el `metadata`. Regresa el `call_id`.

Antes de cada llamada, el despachador revisa (en `core/limits.py`):
1. Modo seguro: si `DEMO_SAFE_MODE=true`, el número tiene que estar en
   `TEST_PHONE_NUMBERS` o en `ALLOWED_DEMO_NUMBERS`. Si no, la persona queda
   `excluded` con `not_allowed_in_safe_mode`.
2. Horario permitido (`CALLING_HOURS`, hora de `BUSINESS_TZ`).
3. Topes diarios (ver [seguridad y límites](50-seguridad-y-limites.md)).

## Despachador (`dispatcher.py`)

```
dispatch(task_id):
  mientras haya lugar (llamadas en curso del encargo < MAX_CONCURRENT_CALLS
                       y en todo el servidor < MAX_CONCURRENT_CALLS_GLOBAL):
      persona = tomar siguiente 'queued' (consulta atómica, ver datos)
      si no hay → salir
      revisar límites → si no pasa, cerrar a la persona con el motivo
      call_id = voice.start_call(...)
      guardar call_id; evento «Llamando…»
      si start_call falla → persona 'failed' con el error; seguir
```

Se llama al aprobar, en cada `call_ended` y en el barrido. Si Retell
responde que se llegó al límite de simultáneas, la persona regresa a
`queued` una sola vez y se espera al siguiente `call_ended`.

## Webhook (`POST /retell/webhook`)

1. Verificar la firma con el SDK oficial (encabezado de firma de Retell y
   la llave de API). Si falla: `401`.
2. Guardar en `calls_log`; si ese `call_id` + evento ya estaba, responder
   `204` y no hacer nada más.
3. Según el evento:
   - **Llamada iniciada:** Retell solo la manda cuando conecta: se guarda
     `call_started_at` y el evento «Contestó Ana López».
   - **Llamada terminada:** guardar `ended_reason`, `duration_s`,
     `recording_url`. Si la persona sigue en `calling`, cerrarla según el
     motivo (tabla abajo). Liberar sus horarios apartados que no confirmó.
     Revisar si el encargo terminó. Llamar al despachador.
   - **Llamada analizada:** guardar `summary` (y `outcome_note` si estaba
     vacío).
4. Responder rápido (`204`). Lo pesado va después de responder si hace
   falta.

### Motivos de fin → estado (si el agente no registró resultado)

Los nombres exactos se toman de la documentación; la intención es:

| Motivo de fin (Retell) | Estado |
|---|---|
| Se llegó al buzón de voz | `voicemail` |
| No contestó, ocupado | `no_answer` |
| Falló la marcación, error de telefonía o de Retell, permisos del proveedor | `failed` |
| Colgó la persona o el agente, inactividad, duración máxima | `other` (con el resumen) |
| Límite de simultáneas | regresar a `queued` una vez |

Este mapeo vive en `core/outcomes.py` y tiene pruebas.

## Barrido

Cada 20 s: liberar apartados vencidos; a quien lleve más de 6 minutos en
`calling`, pedir su llamada a Retell (`get_call`) y cerrarla con lo que
diga; volver a llamar al despachador de cada encargo en `calling`.

## Telnyx → Retell

Retell no vende el número (Bruno no ha hecho su verificación). Se usa un
número de Telnyx conectado por SIP. Pasos, a verificar en la guía oficial
de Retell para Telnyx:

1. **En Telnyx (lo hace Bruno):** una conexión SIP con credenciales
   (usuario y contraseña) para salida; un perfil de salida con **México
   permitido** como destino; un número asignado a esa conexión. Mejor un
   número mexicano; si comprarlo pide trámites que no salen hoy, uno de
   Estados Unidos funciona para el video (avisándoles a los que van a
   contestar).
2. **Importar a Retell (lo hace el script):** `setup_retell.py
   --import-number` usa Importar número del SDK con el número en E.164, la
   URI de terminación de Telnyx, usuario y contraseña, y el agente de
   salida. Telnyx pide un encabezado `X-Telnyx-Username` en las llamadas
   salientes. *Verificado:* la guía de Telnyx de Retell lo confirma, pero
   Importar número no tiene campo de encabezados; se manda en cada llamada con
   `custom_sip_headers` de Crear llamada (`voice/retell.py`).
3. **Probar:** una llamada a un número de `TEST_PHONE_NUMBERS`. Si falla con
   un error de permisos del proveedor, revisar credenciales, encabezado y
   el perfil de salida.

Plan B si Telnyx se atora más de una hora: que Bruno haga la verificación
de Retell y compre ahí un número (solo cambia `RETELL_FROM_NUMBER`).

## Pruebas

- Unitarias: mapeo de motivos de fin, transiciones de estados, límites y
  modo seguro.
- Integración con base de datos real: funciones de horarios (ver
  [horarios](22-horarios.md)), webhook repetido que no pisa un resultado.
- Webhook con firma falsa → `401`.
- Llamadas reales: solo a `TEST_PHONE_NUMBERS`, máximo 10 por sesión de
  trabajo de Code, y anotadas en la bitácora.
