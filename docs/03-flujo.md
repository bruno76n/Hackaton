# Flujo

> **Qué cubre:** el recorrido completo de un encargo, de la foto a la lista
> resuelta, y las máquinas de estados del encargo y de cada persona.
> **Se construye en:** F1 (lectura y revisión), F2 (llamadas), F3 (panel).
> **Se conecta con:** [datos](11-datos.md), [API](12-api.md),
> [lector](20-lector.md), [llamadas con Retell](21-llamadas-retell.md),
> [horarios](22-horarios.md), [panel de Deska](30-panel-deska.md).

## El recorrido

1. **Nuevo encargo (panel).** La persona escribe quién llama («Consultorio
   de la Dra. Ana Ruiz»), suelta la foto, el Excel o el CSV, y escribe el
   encargo en palabras normales. Aprieta «Preparar».
2. **Leer (servidor).** Se crea el encargo en estado `reading`. El lector
   saca la lista, el tipo de encargo, las instrucciones para el agente y los
   horarios libres. Tarda de 5 a 30 segundos. Pasa a `review`, o a
   `read_failed` si no pudo.
3. **Revisar (panel).** La persona ve la lista: puede corregir nombres,
   teléfonos y citas, quitar personas, agregar o quitar horarios libres y
   ajustar el encargo. Las filas con problemas (teléfono inválido o
   repetido, dato que no se leyó) se marcan. Aprieta «Llamar a N personas» y
   confirma en un diálogo dentro del panel: «Se van a hacer N llamadas
   reales».
4. **Llamar (servidor).** El encargo pasa a `calling`. El despachador lanza
   hasta `MAX_CONCURRENT_CALLS` llamadas a la vez; cuando una termina,
   lanza la siguiente. Durante cada llamada, el agente consulta, aparta y
   confirma horarios con el servidor.
5. **En vivo (panel).** La lista se actualiza cada 2 segundos: estado de
   cada fila, lo que se acordó y una línea de eventos («Luis pasó al jueves
   17, 5:00 pm»).
6. **Resultado (panel).** Cuando ya no quedan llamadas, el encargo pasa a
   `done`. El panel muestra el resumen («De 12: 7 confirmadas, 3 movidas,
   1 canceló, 1 sin contestar») y el botón «Guardar lista» (CSV).

## Estados del encargo (`tasks.status`)

```
reading ──► review ──► calling ──► done
   │           │          │
   ▼           ▼          ▼
read_failed  cancelled  cancelled
```

| Estado | Qué significa | Quién lo cambia |
|---|---|---|
| `reading` | El lector está trabajando | Se crea así |
| `read_failed` | El lector no pudo (archivo ilegible, sin personas) | Lector |
| `review` | Lista lista para revisar y editar | Lector |
| `calling` | Aprobado; hay llamadas pendientes o en curso | Aprobar |
| `done` | Todas las personas tienen estado final | Despachador |
| `cancelled` | La persona canceló. Las llamadas en curso terminan solas; las pendientes ya no salen | Cancelar |

Solo se edita en `review`. Cancelar se puede en `review` y en `calling`.

## Estados de cada persona (`people.status`)

**Antes y durante:**

| Estado | Qué significa |
|---|---|
| `excluded` | Quitada en la revisión, o teléfono inválido. No se llama |
| `queued` | Aprobada, esperando turno |
| `calling` | Llamada en curso |

**Finales (resultado):**

| Estado | Qué significa | Lo marca |
|---|---|---|
| `confirmed` | Confirmó su cita original | Agente (`record_outcome`) |
| `rescheduled` | Aceptó un horario nuevo (queda en `new_slot_id`) | Servidor al confirmar el horario |
| `cancelled` | Canceló su cita | Agente |
| `notified` | Recibió el aviso (encargos de avisar) | Agente |
| `no_slot` | Quería moverse pero ningún horario le quedó | Agente |
| `wrong_person` | Contestó otra persona; se dejó recado con ella | Agente |
| `do_not_call` | Pidió que no le llamen | Agente |
| `other` | Pasó algo distinto; ver la nota | Agente |
| `voicemail` | Entró el buzón; se dejó recado | Webhook de Retell |
| `no_answer` | No contestó o estaba ocupado | Webhook de Retell |
| `failed` | La llamada no se pudo hacer | Webhook o barrido |

Reglas:
- Una persona llega a estado final una sola vez. Si el agente registró un
  resultado y después llega el webhook, gana el resultado del agente; el
  webhook solo agrega resumen, duración y motivo de fin.
- Si la llamada terminó sin que el agente registrara resultado, el
  estado sale del motivo de fin (ver la tabla de motivos en
  [llamadas con Retell](21-llamadas-retell.md)) y, si fue una plática normal,
  queda `other` con el resumen de Retell.
- Las transiciones válidas viven en `server/app/core/states.py` y tienen
  pruebas.

## Eventos (la línea en vivo)

Cada cambio importante escribe un renglón en `events` con un texto ya
listo para mostrarse. El panel los muestra en orden. Textos en
[diseño y textos](31-diseno-y-textos.md).
