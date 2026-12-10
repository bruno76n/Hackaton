# Panel para agentes

> **Qué cubre:** el segundo panel, «Ronda para agentes», con acciones que
> los agentes de Deska pueden usar, para los 3 puntos extra.
> **Se construye en:** F6, **solo si Bruno lo dice** y después de F5.
> **Se conecta con:** [MCP](40-mcp.md), [panel de Deska](30-panel-deska.md),
> [entrega y video](80-entrega-y-video.md).

Antes de programar, lee en la documentación de Deska: «MCP para paneles»,
la referencia de `panel.json`, las salas y la publicación (enlaces en
`referencias/enlaces-oficiales.md`).

## Por qué es un panel aparte

En Deska, un panel que declara acciones para agentes (`agent`) **no puede
usar red, embeds, cuenta ni abrir enlaces**, y esa restricción queda para
todas las versiones de ese `id`. Solo puede usar el almacenamiento, los
archivos y los servicios de Deska (salas y `sync`). Por eso:

- El panel «Ronda» (F3) usa red y habla con el servidor.
- El panel «Ronda para agentes» (`panel-agents/`, otro `id`, por ejemplo
  `ronda-agentes`) no tiene red. Es un tablero en el lienzo que **el agente
  llena y lee** con acciones.
- **El agente es el puente:** con el [MCP](40-mcp.md) habla con el
  servidor y con las acciones del panel muestra y lee lo que pasa en el
  lienzo.

## Acciones (máximo 16, nombres de hasta 40 caracteres)

| Acción | Tipo | Entrada / salida | Qué hace |
|---|---|---|---|
| `show_task` | write | `task_id`, `business_name`, `goal_summary`, `people` (`position`, `name`, `phone_display`, `original_label`), `slots` (etiquetas) | Pinta la lista «por aprobar» en el panel, con casillas y botón «Aprobar» |
| `read_approval` | read | sale `task_id`, `approved` (bool), `excluded_positions` (lista) | El agente lee si la persona aprobó en el lienzo y a quién quitó |
| `update_rows` | write | `task_id`, `rows` (`position`, `status_label`, `detail`), `summary_line`, `events` (textos) | Actualiza la lista en vivo con lo que el agente obtuvo de `wait_for_updates` |
| `read_task` | read | sale lo que el panel tiene guardado | Para retomar |
| `clear_task` | write | — | Limpia el tablero |

Esquemas con el subconjunto de JSON Schema que pide Deska: textos con
`maxLength`, arreglos con `maxItems` (20 personas, 40 horarios, 20
eventos), máximo 4 niveles. Respuesta en menos de 30 segundos.

Dex solo puede usar las acciones de escritura; el flujo completo (que
necesita `read_approval`) lo hace una tarea de Claude Code dentro de Deska.

## El recorrido con un agente

1. La persona, en una tarea de Claude Code dentro de Deska: «La doctora no
   viene hoy, aquí está la foto de su agenda, pásalos al jueves o viernes en
   la tarde. Usa Ronda».
2. El agente lee la foto, llama a `create_task` (MCP) y a `show_task`
   (panel).
3. La persona revisa en el lienzo y aprieta «Aprobar».
4. El agente lee `read_approval`, llama a `start_calls` (MCP) con las
   personas aprobadas.
5. Mientras haya llamadas: `wait_for_updates` (MCP) → `update_rows`
   (panel).
6. Al final, `update_rows` con el resumen, y el agente lo reporta.

Las instrucciones para el agente van en `panel-agents/COMO-USAR.md` (un
texto que la persona le puede pegar a su agente o que el agente lee), y el
`agent.summary` del `panel.json` las resume en una línea.

## Reglas de Deska que hay que cumplir

- El permiso `agent` se pide al instalar y se puede rechazar: sin él, el
  panel muestra «Este tablero lo llenan tus agentes» y no truena.
- Cada versión con `agent` pasa por revisión: enviarla en cuanto funcione.
- Probar en tema claro y oscuro.

## Criterio de terminado

En Deska, una tarea de Claude Code con el MCP de Ronda y este panel
instalado hace el recorrido completo con 2 números de prueba: la lista
aparece en el lienzo, se aprueba ahí, suenan los teléfonos y el tablero
se llena hasta el resumen.
