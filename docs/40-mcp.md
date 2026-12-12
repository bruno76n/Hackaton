# Servidor MCP

> **Qué cubre:** las herramientas MCP de Ronda para que cualquier agente
> (Claude Code dentro de Deska, Claude, ChatGPT) cree y lance encargos.
> **Se construye en:** F5, **solo si Bruno lo dice** después de F4.
> **Se conecta con:** [API](12-api.md) (misma lógica), [panel para agentes](41-panel-agentes.md),
> [seguridad y límites](50-seguridad-y-limites.md).

## Para qué

- Es lo que permite que un agente de Deska lance las llamadas: el panel
  con acciones para agentes no puede usar red (ver [panel para agentes](41-panel-agentes.md)),
  así que el agente usa este MCP para hablar con el servidor.
- Es la pieza que después se muda a Dialmoose MCP.

## Cómo se monta

- SDK oficial de MCP para Python **v2** (`mcp>=2.3`, clase `MCPServer`),
  transporte Streamable HTTP, montado en la misma app de FastAPI con
  `app.mount("/", …)` al final de las rutas; el endpoint queda en `/mcp`
  (`server/app/mcp_server.py`). La lifespan de la app entra a
  `mcp.session_manager.run()`, como pide la documentación para apps montadas.
- Sin sesiones (`stateless_http=True`) y con respuestas JSON
  (`json_response=True`): cada llamada es un POST suelto. Así no importa a qué
  réplica llegue.
- **Host permitido:** el SDK rechaza con `421` cualquier `Host` que no esté en
  su lista (protección contra DNS rebinding). La lista sale de
  `PUBLIC_BASE_URL` más `127.0.0.1` y `localhost`. En Railway,
  `PUBLIC_BASE_URL` tiene que ser el dominio público o el MCP no contesta.
- Acceso: el mismo encabezado `X-Access-Code`. Lo revisa `AccessGuard` antes de
  llegar al MCP (sin código activo, `401` con el error en español; cualquier
  otra ruta no atendida, `404`). Para Claude Code (sintaxis confirmada en su
  documentación):
  `claude mcp add --transport http ronda https://<host>/mcp --header "X-Access-Code: <código>"`
- **Código en la dirección:** `/mcp/<código>` (con o sin diagonal final)
  funciona igual que `/mcp` con `X-Access-Code`, para los clientes que no
  mandan encabezados, como los conectores de Claude en la web. `CodeInPath`
  (en `app/mcp_server.py`) saca el código de la ruta, lo pone en
  `X-Access-Code` y reescribe la ruta a `/mcp`; luego `AccessGuard` lo valida
  como siempre (equivocado, `401`). Si llegan los dos, manda el de la ruta.
  Para que el código no quede en los logs, el access log de uvicorn muestra
  `/mcp/***` (`HideAccessCode` en `app/main.py`).
- **Sin lógica propia:** cada herramienta llama a las mismas funciones que
  usan los endpoints `/v1/` (mismos topes, modo seguro y estados): la vista
  del encargo vive en `app/task_view.py` y la creación en
  `app/reading.py` (`create_from_list`).
- Nombres y descripciones en inglés; los mensajes que regresan, en
  español. Las fallas que el agente puede corregir regresan como error de
  herramienta (`is_error`) con el mensaje en español.

## Herramientas

| Herramienta | Entrada | Qué hace |
|---|---|---|
| `create_task` | `business_name`, `request_text`, `people` (lista de `{name, phone, original_at?, note?}`, de 1 a 20), `free_ranges?` (`[{start, end}]`), y opcionales `slot_minutes`, `kind`, `goal_summary`, `agent_instructions` | Crea el encargo ya en `review`. El agente ya leyó la foto por su cuenta, así que aquí no se usa el lector de imágenes; pero sí se usa Claude para armar `kind`, `goal_summary`, `agent_instructions` y los horarios desde `request_text` si no vienen. Si el agente los manda todos (y `free_ranges`, aunque sea vacío), no se llama al lector |
| `get_task` | `task_id`, `after_event?` | Lo mismo que `GET /v1/tasks/{id}` |
| `exclude_people` | `task_id`, `positions` (números de fila; `[]` incluye a todos) | Lo mismo que destildar personas en «Revisar»: deja fuera exactamente a esas y vuelve a revisar la lista. Solo en `review`. Lo usa el agente cuando la persona quitó gente en el [panel para agentes](41-panel-agentes.md) |
| `start_calls` | `task_id`, `confirm_count` | Lo mismo que aprobar. La descripción le dice al agente: «Show the list to the user and get explicit confirmation before calling this. Real phone calls will be made.» |
| `wait_for_updates` | `task_id`, `after_event`, `timeout_s` (máx. 25) | Espera hasta que haya eventos nuevos o se acabe el tiempo (o regresa de inmediato si el encargo ya no está llamando); regresa `status`, contadores, `summary_line`, el resultado de cada persona (con su `position` y `answered`: si su llamada ya conectó), los eventos y `next_cursor`. Sirve para que el agente siga el avance sin sondear a ciegas |
| `cancel_task` | `task_id` | Lo mismo que cancelar |

## Criterio de terminado

Desde Claude Code (en la terminal o dentro de Deska), con el MCP agregado:
«Crea una ronda para el Consultorio Ruiz con estas 2 personas (números de
prueba) y confírmales la cita de mañana». El agente crea el encargo,
muestra la lista, pide confirmación, lanza las llamadas, sigue el avance
con `wait_for_updates` y reporta el resultado. En el panel «Ronda» el mismo
encargo aparece en «Encargos recientes» y se ve en vivo.

**Estado (2026-12-11):** probado con lector y voz simulados, por HTTP real, en
modo legado y moderno del protocolo: un agente crea la ronda, la muestra,
lanza las llamadas, sigue el avance y reporta; el mismo encargo aparece en el
panel y se ve en vivo. Falta repetirlo con Claude Code y 2 números de prueba
reales.

## Úsalo desde Claude en la web

Los conectores de Claude en la web no mandan encabezados, así que el código va
dentro de la dirección:

1. En Claude, entra a **Personalizar › Conectores › Agregar › Personalizado › Web**.
2. Ponle de nombre «Ronda» y pega la dirección con tu código:
   `https://ronda-demo.up.railway.app/mcp/<tu código>`
3. En un chat nuevo, con el conector activo, pídele por ejemplo: «Aquí está la
   agenda de hoy del consultorio de la Dra. Ruiz. La doctora no viene:
   muéstrame la lista en Ronda y, cuando te diga que sí, pásalos al jueves en
   la tarde».

Claude arma la ronda, te enseña la lista, llama solo cuando le dices que sí y
te va contando cómo va hasta el resumen. La dirección lleva tu código: no la
compartas.
