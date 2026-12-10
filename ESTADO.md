# Estado

> Lo actualiza Claude Code al cerrar cada fase. Es lo primero que se lee.

**Fase en curso:** F4, pulido (F0–F3 construidas; esperan llaves para probarse con servicios reales).
**Entrega del hackathon:** viernes 11 de diciembre de 2026, en la noche.

## Fases

| Fase | Qué | Estado |
|---|---|---|
| F0 | Arranque: repositorio, servidor mínimo, base de datos, despliegue | Verde en local; falta Railway |
| F1 | Lector: de foto, Excel o CSV a lista revisable | Construida; falta probar con la llave de Anthropic |
| F2 | Llamadas: Retell, horarios apartados, resultados | Construida (83 pruebas); faltan llamadas reales |
| F3 | Panel de Deska «Ronda» | Construida y probada en simulador; falta cargarla en Deska |
| F4 | Pulido del demo y envío del panel a revisión | Pendiente |
| F5 | Servidor MCP propio (solo si Bruno lo dice) | En espera |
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
- [ ] Deska 1.26.0 o posterior instalado en la Mac

## Último cierre

2026-12-10 · F3: panel completo y probado en Chromium con SDK falso y voz
simulada (de punta a punta, recarga a mitad, claro y oscuro). Siguiente:
F4 (README, ejemplos limpios, capturas, errores).
