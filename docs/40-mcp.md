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

- SDK oficial de MCP para Python, transporte HTTP (el «streamable HTTP» de
  la especificación), montado en la misma app de FastAPI en `/mcp`, sin
  estado entre peticiones si el SDK lo permite. Verificar en la
  documentación oficial cómo montarlo dentro de FastAPI.
- Acceso: el mismo encabezado `X-Access-Code`. Para Claude Code:
  `claude mcp add --transport http ronda https://<host>/mcp --header "X-Access-Code: <código>"`
  (verificar la sintaxis en la documentación de Claude Code).
- **Sin lógica propia:** cada herramienta llama a las mismas funciones que
  usan los endpoints `/v1/` (mismos topes, modo seguro y estados).
- Nombres y descripciones en inglés; los mensajes que regresan, en
  español.

## Herramientas

| Herramienta | Entrada | Qué hace |
|---|---|---|
| `create_task` | `business_name`, `request_text`, `people` (lista de `{name, phone, original_at?, note?}`), `free_ranges?` | Crea el encargo ya en `review`. El agente ya leyó la foto por su cuenta, así que aquí no se usa el lector de imágenes; pero sí se usa Claude para armar `kind`, `goal_summary` y `agent_instructions` desde `request_text` si no vienen |
| `get_task` | `task_id`, `after_event?` | Lo mismo que `GET /v1/tasks/{id}` |
| `start_calls` | `task_id`, `confirm_count` | Lo mismo que aprobar. La descripción le dice al agente: «Show the list to the user and get explicit confirmation before calling this. Real phone calls will be made.» |
| `wait_for_updates` | `task_id`, `after_event`, `timeout_s` (máx. 25) | Espera hasta que haya eventos nuevos o se acabe el tiempo; regresa los eventos y los contadores. Sirve para que el agente siga el avance sin sondear a ciegas |
| `cancel_task` | `task_id` | Lo mismo que cancelar |

## Criterio de terminado

Desde Claude Code (en la terminal o dentro de Deska), con el MCP agregado:
«Crea una ronda para el Consultorio Ruiz con estas 2 personas (números de
prueba) y confírmales la cita de mañana». El agente crea el encargo,
muestra la lista, pide confirmación, lanza las llamadas, sigue el avance
con `wait_for_updates` y reporta el resultado. En el panel «Ronda» el mismo
encargo aparece en «Encargos recientes» y se ve en vivo.
