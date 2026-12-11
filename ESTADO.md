# Estado

> Lo actualiza Claude Code al cerrar cada fase. Es lo primero que se lee.

**Fase en curso:** detenida tras F6: esperando llaves, Railway y Deska de Bruno para las llamadas reales y para cargar y enviar los dos paneles.
**Entrega del hackathon:** viernes 11 de diciembre de 2026, en la noche.

## Fases

| Fase | Qué | Estado |
|---|---|---|
| F0 | Arranque: repositorio, servidor mínimo, base de datos, despliegue | Verde en local; falta Railway |
| F1 | Lector: de foto, Excel o CSV a lista revisable | Construida; falta probar con la llave de Anthropic |
| F2 | Llamadas: Retell, horarios apartados, resultados | Construida (83 pruebas); faltan llamadas reales |
| F3 | Panel de Deska «Ronda» | Construida y probada en simulador; falta cargarla en Deska |
| F4 | Pulido del demo y envío del panel a revisión | Todo lo que no depende de llaves, hecho; falta el ensayo con llamadas reales y el envío (Bruno) |
| F5 | Servidor MCP propio | Construida y probada con el simulador; falta probarla con Claude Code y números reales |
| F6 | Panel para agentes de Deska | Construida y probada con el simulador y un Deska falso; falta cargarla en Deska, probarla con Claude Code y enviarla a revisión |

## Falta de Bruno

Lo que Code no puede hacer solo. Detalle de cada punto en
`docs/60-despliegue.md`, sección «Lo que pone Bruno».

- [x] Repositorio con acceso para Claude (es `bruno76n/Hackaton`, no `ronda`)
- [ ] Entorno «Ronda» en claude.ai/code: la red ya está; faltan las variables (`docs/65-nube.md`)
- [ ] `DATABASE_URL` de Neon (solo en Railway)
- [ ] Proyecto en Railway conectado al repositorio, rama `main`, carpeta `server/`, dominio `ronda-demo.up.railway.app` (o avisar cuál quedó)
- [ ] `RONDA_ANTHROPIC_API_KEY`
- [ ] `RETELL_API_KEY` y saldo en Retell
- [ ] Telnyx: conexión SIP con credenciales, número asignado y México
      permitido en el perfil de salida
- [ ] `TEST_PHONE_NUMBERS`: sus números para las pruebas
- [ ] `ACCESS_CODES`: códigos para el demo y los jueces
- [ ] `PUBLIC_BASE_URL` en Railway igual al dominio público (lo usan Retell y el MCP)
- [ ] Deska 1.26.0 o posterior instalado en la Mac (2.9.0 o posterior para el panel para agentes)
- [ ] Cargar `panel/` y `panel-agents/` en Deska, probarlos y enviarlos a revisión

## Último cierre

2026-12-11 · F6: panel «Ronda para agentes» (`panel-agents/`, sin red, cinco
acciones) y en el MCP la herramienta `exclude_people` (y `position` en
`wait_for_updates`). 87 pruebas en verde. Demostrado con el simulador y un
Deska falso que revisa entradas y respuestas con los esquemas: el agente
crea la ronda, la muestra, la persona quita a una y aprueba en el tablero,
el agente lanza solo a las aprobadas y llena el tablero hasta el resumen;
sin permiso de agente, con el MCP apagado y en página oculta no truena.
Siguiente, con Deska y las llaves: cargar los dos paneles, «Probar una
acción», el recorrido con Claude Code y 2 números de prueba, y enviar los
dos a revisión. Ya listos para ese momento: `scripts/probar-servidor.sh`
(revisar Railway sin llamar), `scripts/foto-agenda.mjs` (la foto del video
con los números del demo) y el guion en `docs/80-entrega-y-video.md`.
