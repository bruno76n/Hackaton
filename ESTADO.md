# Estado

> Lo actualiza Claude Code al cerrar cada fase. Es lo primero que se lee.

**Fase en curso:** detenida tras F5: esperando llaves, Railway y Deska de Bruno para las llamadas reales. F6 no se empieza sin Bruno.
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
| F6 | Panel para agentes de Deska (solo si Bruno lo dice) | En espera |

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
- [ ] Deska 1.26.0 o posterior instalado en la Mac

## Último cierre

2026-12-11 · F5: servidor MCP en `/mcp` con las cinco herramientas, la misma
lógica que `/v1/` y 86 pruebas en verde. Demostrado con el simulador (un
agente crea, lanza y sigue la ronda; el panel la ve en vivo). Siguiente, con
las llaves: Railway, `setup_retell`, llamada de prueba, ensayo general, y
repetir F5 con `claude mcp add` y 2 números de prueba.
