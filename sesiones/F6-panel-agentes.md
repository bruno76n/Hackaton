# F6: Panel para agentes (opcional)

> **Estado:** Construida y probada con el simulador; falta probarla en Deska y enviarla (Bruno).
> **Antes de empezar:** lee [forma de trabajo](../docs/70-forma-de-trabajo.md).
> Índice: [plan](PLAN.md).

## Depende de

[F5](F5-mcp.md) en verde y la orden de Bruno.

## Objetivo

Un segundo panel, sin red, con acciones que los agentes de Deska usan para
mostrar y seguir una ronda en el lienzo. Vale los 3 puntos extra.

## Qué se construye

1. **Leer** «MCP para paneles», la referencia de `panel.json` y la
   publicación en la documentación de Deska.
   Leer: [panel para agentes](../docs/41-panel-agentes.md).
2. **`panel-agents/`** con `panel.json` (otro `id`, permiso `agent`, sin
   `network`), las cinco acciones y su vista (lista por aprobar con botón
   «Aprobar», luego la lista en vivo y el resumen). Mismo estilo que el
   panel «Ronda»; puede copiar su CSS, pero no compartir archivos entre
   paneles.
   Leer: [panel para agentes](../docs/41-panel-agentes.md), [diseño y textos](../docs/31-diseno-y-textos.md).
3. **`panel-agents/COMO-USAR.md`:** las instrucciones para el agente.
4. **Capturas** y lista para enviar a revisión.

## Criterios de terminado

Los de [panel para agentes](../docs/41-panel-agentes.md) («Criterio de
terminado»), con 2 números de prueba. Bruno lo carga en Deska y confirma.
