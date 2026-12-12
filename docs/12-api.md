# API

> **Qué cubre:** los endpoints del servidor, sus contratos JSON, errores,
> CORS y cómo se identifica quien llama.
> **Se construye en:** F0 (salud, CORS, acceso), F1 (crear, leer, editar),
> F2 (aprobar, cancelar, funciones y webhooks de Retell), F3 (lo que pida
> el panel).
> **Se conecta con:** [flujo](03-flujo.md), [datos](11-datos.md),
> [panel de Deska](30-panel-deska.md), [llamadas con Retell](21-llamadas-retell.md),
> [seguridad y límites](50-seguridad-y-limites.md).

## Reglas generales

- Base: `https://<host de Railway>`. Rutas del panel bajo `/v1/`.
- **Acceso:** toda ruta `/v1/*` exige el encabezado `X-Access-Code` con un
  código activo de `access_codes`. Sin él: `401`. Cada encargo pertenece al
  código que lo creó; otro código no lo ve (`404`).
- **CORS:** los paneles de Deska mandan `Origin: null`. El servidor responde
  `Access-Control-Allow-Origin: *`, acepta el encabezado `X-Access-Code` y
  `Content-Type`, y contesta los `OPTIONS` de verificación previa. No se
  usan cookies.
- **Errores:** siempre `{"error": {"code": "...", "message": "..."}}`. El
  `message` está en español y se puede mostrar tal cual en el panel. Códigos:
  `unauthorized`, `not_found`, `invalid_state`, `validation`, `limit_reached`,
  `outside_hours`, `file_unreadable`, `server_error`.
- Fechas en ISO 8601 con zona. Además, cada hora que el panel muestra viene
  con su etiqueta en español ya armada (`label`), para que el panel no
  formatee fechas.

## Panel

### `GET /health`
Sin acceso. `{"ok": true, "version": "..."}`.

### `GET /v1/me`
Valida el código. `{"label": "Jueces", "limits": {...}, "calling_hours": "8:00–21:00", "safe_mode": true}`.
Además `calling_hours_label` («8:00 am a 9:00 pm», para mostrarlo tal cual) y
`max_attempts_per_person` (2: una llamada y, si Retell no tenía línea, un
reintento).

### `POST /v1/tasks`
`multipart/form-data` con `business_name` (texto), `request_text` (texto) y
`file` (opcional: JPG, PNG, HEIC, WebP, XLSX o CSV, máximo 10 MB).
Responde `202` con `{"id": "...", "status": "reading"}` y arranca el lector
de fondo. También acepta crear sin archivo si el texto trae la lista.

### `GET /v1/tasks`
Los últimos 10 encargos del código, para retomar uno: `[{id, status,
business_name, request_text, goal_summary, counts, summary_line, created_at}]`.
`request_text` es el título de cada ronda en «Tus rondas».

### `GET /v1/tasks/{id}?after_event={cursor}`
El estado completo. Es lo que el panel sondea cada 2 segundos.

```json
{
  "id": "…",
  "status": "calling",
  "business_name": "Consultorio de la Dra. Ana Ruiz",
  "request_text": "…",
  "kind": "reschedule",
  "goal_summary": "Mover las citas de hoy al jueves o viernes en la tarde",
  "agent_instructions": "…",
  "read_notes": ["No se leyó bien el teléfono de la fila 4"],
  "people": [
    {
      "id": "…", "position": 1, "name": "Ana López",
      "phone_e164": "+523312345678", "phone_display": "33 1234 5678",
      "original_at": "2026-12-11T10:00:00-06:00", "original_label": "hoy 10:00 am",
      "status": "rescheduled", "status_label": "Movida",
      "new_slot_label": "jueves 17, 5:00 pm",
      "outcome_note": "Prefiere tarde", "summary": "…",
      "issues": []
    }
  ],
  "slots": [{"id": "…", "starts_at": "…", "label": "jueves 17, 5:00 pm", "status": "taken"}],
  "counts": {"total": 12, "queued": 3, "calling": 4, "confirmed": 2, "rescheduled": 1, "...": 0},
  "summary_line": "De 12: 2 confirmadas, 1 movida…",
  "events": [{"id": 41, "text": "Movió su cita a jue 17, 5:00 pm", "person_id": "…", "at": "…"}],
  "next_cursor": 41
}
```

Campos además del ejemplo: `request_text`, `slot_minutes`, `file_name`,
`callable_count` (en `review`, cuántas personas se van a llamar: es el número
que pide `approve`; `null` en otros estados), en cada persona `phone_raw`,
`note`, `included` (la casilla «Llamar»), `duration_s`, y en cada horario su
`code` (`h1`, `h2`…, el que usa la llamada). Cada evento trae también `kind`.

Campos de la v2 (pantalla «En vivo» y tablero): cada evento trae `person_id`
(`null` si es del encargo, como `task_done`); cada persona, `call_started_at`
(cuándo contestó; `null` mientras marca o si nunca conectó: en `calling` sin él
está «Marcando», con él «En llamada»); cada horario, `day_label` («Jue 17»),
`time_label` («4:00 pm»), y `person_id` y `person_name` de quien lo tiene
apartado (`held`) o tomado (`taken`), `null` si está libre. Al conectar, el
webhook agrega un evento `answered` («Contestó Ana López») con `person_id`.

`events` trae solo los posteriores a `after_event`. `issues` lista
problemas de la fila para la revisión (`invalid_phone`, `duplicate_phone`,
`missing_name`, `not_allowed_in_safe_mode`).

### `PATCH /v1/tasks/{id}`
Solo en `review`. Cambia `business_name`, `goal_summary`,
`agent_instructions` y `slot_minutes`.

### `PUT /v1/tasks/{id}/people`
Solo en `review`. Reemplaza la lista completa con lo editado:
`[{id?, name, phone, original_at?, note?, include: bool}]`. El servidor
normaliza teléfonos y recalcula `issues`.

### `PUT /v1/tasks/{id}/slots`
Solo en `review`. Reemplaza los horarios libres: `[{starts_at}]` o rangos
`[{from, to}]` que el servidor expande con `slot_minutes`.

### `POST /v1/tasks/{id}/approve`
Cuerpo `{"confirm_count": 12}`. Tiene que coincidir con las personas
incluidas y sin problemas, o responde `validation`. Revisa topes y horario
permitido (ver [seguridad y límites](50-seguridad-y-limites.md)). Pasa a
`calling`, pone a las personas en `queued` y llama al despachador.

### `POST /v1/tasks/{id}/cancel`
En `review` o `calling`. Las pendientes pasan a `excluded`; las que están
en curso terminan solas.

### `GET /v1/tasks/{id}/result.csv`
La lista resuelta en CSV (UTF-8 con BOM para que Excel lea los acentos):
nombre, teléfono, cita original, resultado, horario nuevo, nota, resumen.

### `GET /v1/tasks/{id}/result.ics`
Las citas movidas en un archivo de calendario (RFC 5545) para «Agregar a mi
calendario». Misma autorización y CORS que `result.csv`.
- Un `VEVENT` por cada persona con horario nuevo (`new_slot_id`); quien solo
  confirmó no lleva evento (su cita ya está en la agenda).
- `SUMMARY`: `Cita: Ana López`. `DTSTART` y `DTEND` en UTC (`…Z`): el inicio
  del horario y `slot_minutes` después.
- `DESCRIPTION`: `Movida desde el sábado 12 de diciembre, 10:00 am. Tel. 33
  1234 5678. Limpieza. Agendada por Ronda.` (la cita original con fecha
  completa, no «hoy», porque el evento se lee otro día; la nota si la hay).
- `UID`: `<person_id>@ronda`; `DTSTAMP`: ahora; `X-WR-CALNAME`: el nombre del
  negocio (o `Ronda`).
- Líneas en CRLF, plegadas a 75 octetos sin partir caracteres UTF-8, con `\ ;
  ,` y saltos de línea escapados.
- `Content-Type: text/calendar; charset=utf-8`,
  `Content-Disposition: attachment; filename="citas-movidas.ics"`.
- Sin citas movidas: `404` con `not_found` (el panel no muestra el botón).

## Retell → servidor

Detalle en [llamadas con Retell](21-llamadas-retell.md).

- `POST /retell/functions/{name}`: las funciones que el agente llama a
  mitad de la llamada. Responden rápido (menos de 1 segundo) y en texto
  corto que el agente pueda decir.
- `POST /retell/webhook`: eventos de la llamada. Verifica la firma; si no es
  válida, `401`.

## MCP (F5)

`/mcp`, con el mismo `X-Access-Code`. Ver [MCP](40-mcp.md).
