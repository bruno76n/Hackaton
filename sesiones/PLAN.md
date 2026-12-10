# Plan de fases

> **Qué cubre:** el orden de las fases, cuánto tiempo deberían tomar y de
> qué depende cada una.
> **Se conecta con:** [forma de trabajo](../docs/70-forma-de-trabajo.md),
> [alcance](../docs/02-alcance.md), `ESTADO.md`.

Entrega: **viernes 11 de diciembre de 2026, en la noche.** El video se
graba el viernes en la tarde, así que F0 a F4 tienen que estar listas el
viernes a media tarde.

| Fase | Archivo | Qué deja funcionando | Tiempo pensado |
|---|---|---|---|
| F0 | [Arranque](F0-arranque.md) | Servidor desplegado en Railway con Neon, acceso por código y CORS | 1 h |
| F1 | [Lector](F1-lector.md) | Foto, Excel o CSV + encargo → lista revisable y editable por API | 2 h |
| F2 | [Llamadas](F2-llamadas.md) | Aprobar → llamadas reales con Retell, horarios apartados, resultados | 4 h |
| F3 | [Panel](F3-panel.md) | El panel «Ronda» en Deska, de punta a punta | 3 h |
| F4 | [Pulido](F4-pulido.md) | Demo listo para grabar: límites, textos, README, capturas | 2 h |
| F5 | [MCP](F5-mcp.md) | Herramientas MCP para agentes | 2 h, solo si Bruno lo dice |
| F6 | [Panel para agentes](F6-panel-agentes.md) | Panel con acciones para los 3 puntos extra | 2 h, solo si Bruno lo dice |

## Orden y dependencias

- F0 → F1 → F2 → F3 → F4, en ese orden.
- F3 puede empezar su parte visual (pantallas con datos de ejemplo) si F2
  se atora esperando algo de Bruno (Telnyx, por ejemplo), y conectarse
  después.
- **Al cerrar F4, Code se detiene y da el reporte.** F5 y F6 solo si Bruno
  lo pide.

## Lo que hace Bruno en paralelo

- Las cuentas y llaves de «Lo que pone Bruno» en
  [despliegue](../docs/60-despliegue.md), empezando por Neon, Railway y
  Telnyx, que son las que más tardan.
- Conseguir de 4 a 6 personas para contestar en el video y sus números.
- Una foto realista de una agenda de consultorio para el demo.
- El guion del video (con el chat de planeación).
