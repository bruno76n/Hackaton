# Panel para agentes

> **Qué cubre:** el segundo panel, «Ronda para agentes», con acciones que
> los agentes de Deska pueden usar, para los 3 puntos extra.
> **Se construye en:** F6 (construida; falta probarla dentro de Deska).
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

Están en `panel-agents/panel.json` (`"sdk": 8` por el `agent.summary`;
permiso `agent`; sin `network`). Las descripciones van en español porque la
persona las lee al instalar y en la página del panel.

| Acción | Tipo | Entrada / salida | Qué hace |
|---|---|---|---|
| `show_task` | write | `task_id`, `business_name`, `goal_summary`, `people` (`position`, `name`, `phone_display`, `original_label`, `issue` opcional con el código del problema), `slots` (etiquetas) | Pinta la lista «Por aprobar», con casillas y el botón «Aprobar». Quien trae `issue` sale tachado y sin casilla. Reemplaza el tablero (lo anterior queda para «Deshacer») |
| `read_approval` | read | sale `task_id`, `approved`, `approved_count`, `excluded_positions` | El agente lee si la persona aprobó en el lienzo, cuántas quedaron y a quién quitó |
| `update_rows` | write | `task_id`, `task_status` (`calling`, `done`, `cancelled`), `rows` (`position`, `status` del servidor, `detail`), `summary_line`, `events` (textos) | Llena la lista en vivo con lo que el agente obtuvo de `wait_for_updates`. Otro `task_id` responde `not_found` y no cambia nada |
| `read_task` | read | sale el encargo, `stage`, `approved`, `excluded_positions`, cada persona (`position`, `name`, `phone_display`, `status`, `detail`), `summary_line`, `events` | Para retomar |
| `clear_task` | write | — | Vacía el tablero; la persona lo recupera con «Recuperar lo que había» |

Esquemas con el subconjunto de JSON Schema que pide Deska: cada texto con
`maxLength` (36 para el id, 200 para nombres, 300 para detalles y avisos),
estados y problemas como `enum`, posiciones de 1 a 20, arreglos con
`maxItems` (20 personas, 40 horarios, 20 eventos), máximo 4 niveles (por eso
`issue` es uno solo y no una lista). Respuesta en menos de 30 segundos.

Las etiquetas en español de cada estado las pone el panel (las mismas de
`server/app/core/messages.py`); el agente solo manda el código.

Dex solo puede usar las acciones de escritura; el flujo completo (que
necesita `read_approval`) lo hace una tarea de Claude Code dentro de Deska.

## Cómo guarda y responde la página

- El tablero vive en `deska.storage` (`board` y `previous` para deshacer),
  así la página oculta que abre Deska para responder (`deska.place ===
  'connector'`) ve lo mismo que la persona; esa página no dibuja nada.
- `deska.on('agent.action')` se registra antes de `deska.ready()`. Los cambios
  van en fila, uno a la vez, y cada uno sube `revision`.
- Al aprobar, además de guardar, ofrece con `deska.agent.offer` el texto
  «Aprobé en el tablero la lista del encargo…»: si el agente no sigue solo,
  la persona pulsa «Enviar a la tarea». La oferta se retira al cambiar de
  etapa.
- Antes de que empiecen las llamadas, «Cambiar la lista» retira la aprobación.

## El recorrido con un agente

1. La persona, en una tarea de Claude Code dentro de Deska: «La doctora no
   viene hoy, aquí está la foto de su agenda, pásalos al jueves o viernes en
   la tarde. Usa Ronda».
2. El agente lee la foto, llama a `create_task` (MCP) y a `show_task`
   (panel).
3. La persona revisa en el lienzo, quita a quien no quiere llamar y aprieta
   «Aprobar».
4. El agente lee `read_approval`, llama a `exclude_people` (MCP) con
   `excluded_positions`, revisa que `callable_count` sea `approved_count` y
   llama a `start_calls`.
5. Mientras haya llamadas: `wait_for_updates` (MCP) → `update_rows`
   (panel).
6. Al final, `update_rows` con el resumen, y el agente lo reporta.

En vivo, una fila en `calling` dice «Marcando» sin marca hasta que en `events`
llega «Contestó <nombre>» (el texto de `messages.ev_answered`); entonces va en
amarillo, «En llamada». Si ese texto cambia, cambia también `answered()` en
`panel-agents/js/views.js`.

Las instrucciones para el agente van en `panel-agents/COMO-USAR.md` (un
texto que la persona le puede pegar a su agente o que el agente lee), y el
`agent.summary` del `panel.json` las resume en una línea.

## Reglas de Deska que hay que cumplir

- El permiso `agent` se pide al instalar y se puede rechazar: sin él, el
  panel muestra «Este tablero lo llenan tus agentes» con un aviso de cómo
  encenderlo, y no truena (`respond` y `offer` fallan con
  `permission_denied` y se atrapan). Con el permiso pero el MCP apagado
  (`agent.connected` con 0), sale un aviso arriba.
- Cada versión con `agent` pasa por revisión: enviarla en cuanto funcione.
- Probar en tema claro y oscuro.

## Criterio de terminado

En Deska, una tarea de Claude Code con el MCP de Ronda y este panel
instalado hace el recorrido completo con 2 números de prueba: la lista
aparece en el lienzo, se aprueba ahí, suenan los teléfonos y el tablero
se llena hasta el resumen.
