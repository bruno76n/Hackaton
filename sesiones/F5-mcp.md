# F5: Servidor MCP (opcional)

> **Estado:** En espera. **Solo si Bruno lo dice.**
> **Antes de empezar:** lee [forma de trabajo](../docs/70-forma-de-trabajo.md).
> Índice: [plan](PLAN.md).

## Depende de

[F4](F4-pulido.md) en verde y la orden de Bruno.

## Objetivo

Que un agente (Claude Code en la terminal o dentro de Deska) cree, lance y
siga una ronda de llamadas con herramientas MCP.

## Qué se construye

1. **Montar MCP** en la app con el SDK oficial de Python, transporte HTTP,
   en `/mcp`, con el mismo acceso por código. Revisar la documentación
   oficial del SDK.
   Leer: [MCP](../docs/40-mcp.md).
2. **Herramientas:** `create_task`, `get_task`, `start_calls`,
   `wait_for_updates`, `cancel_task`, reutilizando las mismas funciones que
   los endpoints `/v1/`. Si hace falta, extraer esa lógica compartida a un
   módulo de servicios para no duplicarla.
   Leer: [MCP](../docs/40-mcp.md), [API](../docs/12-api.md).
3. **Instrucciones de conexión** en el README.

## Criterios de terminado

Los de [MCP](../docs/40-mcp.md) («Criterio de terminado»), con 2 números de
prueba.
