# Simulador de Ronda

> **Qué es:** el servidor real con un lector falso y una voz que finge las
> llamadas, más dos Deska falsos, para probar de punta a punta el panel
> «Ronda», el MCP y el panel «Ronda para agentes» **sin llaves y sin llamar a
> nadie**. Con esto se probaron F3 a F6. Contexto: [trabajar en local](../../docs/66-local.md).

## Qué necesita

- Postgres corriendo con usuario y contraseña `postgres` en `localhost:5432`
  (o la variable `SIM_DATABASE_URL`). Usa su propia base, `ronda_sim`.
- El puerto 8000 libre, o elige otro con `SIM_PORT` (lo leen `arrancar.sh`,
  el servidor y los recorridos: `SIM_PORT=8100` en las dos terminales).
- Las dependencias del servidor (`cd server && uv sync`).
- Para los recorridos en navegador: Node 20 o posterior y Playwright. En la
  Mac, una vez: `cd scripts && npm install && npx playwright install chromium`.
  En la nube ya viene.

## Cómo se usa

En una terminal, deja corriendo:

```bash
bash scripts/simulador/arrancar.sh --limpio
```

En otra, el recorrido que quieras (desde la raíz del repositorio):

| Comando | Qué prueba |
|---|---|
| `node scripts/simulador/panel.mjs [web\|deska] [light\|dark] [carpeta]` | Ronda v2 completa por la interfaz: acceso, nueva con la agenda de ejemplo, revisar, llamar, en vivo, lista trabajada y guardar; falla si hay errores en la consola |
| `node scripts/simulador/escenario-video.mjs [--capturas carpeta] [light\|dark]` | El escenario del video (5 papeles, incluida la llamada clave del horario ya apartado) y comprueba el guion |
| `cd server && uv run python ../scripts/simulador/agente-mcp.py` | Un agente que usa el MCP: crea, lanza y sigue la ronda |
| `node scripts/simulador/tablero.mjs dark` | El panel para agentes con un agente simulado: MCP + acciones del panel + la persona aprueba en el tablero |
| `node scripts/simulador/tablero-limites.mjs` | El panel para agentes sin permiso, con el MCP apagado y como página oculta |
| `python3 scripts/simulador/revisar-manifiesto.py panel-agents/panel.json` | Que el `panel.json` cumpla las reglas de Deska para paneles con MCP |

También puedes abrir los paneles en el navegador, pero sin Deska no
arrancan: el SDK falso lo ponen los scripts (interceptan `/__deska/sdk.js`).

## Lo que finge

- **La voz** (`servidor.py`): cada llamada espera de 4 a 8 segundos y le
  manda al servidor las funciones y el webhook firmados que mandaría Retell.
  Los guiones se turnan: mover, confirmar, buzón, cancelar, no contesta.
  Números permitidos: `+52 33 1234 5678`, `33 2345 6789`, `33 3456 7890`,
  `33 4567 8901` y `33 5678 9012`.
- **El lector** es el falso de las pruebas (`server/tests/fakes.py`).
- **Deska** (`deska-falso.js` y `deska-falso-agentes.js`): temas,
  almacenamiento, título, aviso, guardar archivo y, para el panel con MCP,
  las llamadas del agente revisadas contra los esquemas de `panel.json`,
  como lo hace Deska.
