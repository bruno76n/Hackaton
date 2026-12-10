# Estado

> Lo actualiza Claude Code al cerrar cada fase. Es lo primero que se lee.

**Fase en curso:** F0, arranque.
**Entrega del hackathon:** viernes 11 de diciembre de 2026, en la noche.

## Fases

| Fase | Qué | Estado |
|---|---|---|
| F0 | Arranque: repositorio, servidor mínimo, base de datos, despliegue | Pendiente |
| F1 | Lector: de foto, Excel o CSV a lista revisable | Pendiente |
| F2 | Llamadas: Retell, horarios apartados, resultados | Pendiente |
| F3 | Panel de Deska «Ronda» | Pendiente |
| F4 | Pulido del demo y envío del panel a revisión | Pendiente |
| F5 | Servidor MCP propio (solo si Bruno lo dice) | En espera |
| F6 | Panel para agentes de Deska (solo si Bruno lo dice) | En espera |

## Falta de Bruno

Lo que Code no puede hacer solo. Detalle de cada punto en
`docs/60-despliegue.md`, sección «Lo que pone Bruno».

- [ ] Repositorio `bruno76n/ronda` con acceso para la app de Claude en GitHub
- [ ] Entorno «Ronda» en claude.ai/code: red y variables (`docs/65-nube.md`)
- [ ] `DATABASE_URL` de Neon (solo en Railway)
- [ ] Proyecto en Railway conectado al repositorio, rama `main`
- [ ] `RONDA_ANTHROPIC_API_KEY`
- [ ] `RETELL_API_KEY` y saldo en Retell
- [ ] Telnyx: conexión SIP con credenciales, número asignado y México
      permitido en el perfil de salida
- [ ] `TEST_PHONE_NUMBERS`: sus números para las pruebas
- [ ] `ACCESS_CODES`: códigos para el demo y los jueces
- [ ] Deska 1.26.0 o posterior instalado en la Mac

## Último cierre

Nada todavía.
