# Estado

> Lo actualiza Claude Code al cerrar cada fase. Es lo primero que se lee.

**Fase en curso:** Cierre (12 de diciembre de 2026). Rediseño v2 y los seis
trabajos del cierre hechos, probados con el simulador y en Railway. **Todo lo
que falta es de Bruno:** variables de Railway para el video,
la familia del video, cargar y enviar los paneles, ensayo y grabación.

## Cierre: qué quedó

- **Rediseño v2:** identidad nueva, app web en https://ronda-demo.up.railway.app/
  con el mismo código del panel, cinco pantallas, «Tus rondas», claro y oscuro.
- **W1:** «Agregar a mi calendario» en la lista trabajada (`result.ics`).
- **W2:** llamada clave a prueba de demo; `scripts/simulador/escenario-video.mjs` en verde.
- **W3:** `node scripts/preparar-video.mjs referencias/ejemplos/familia.local.csv` y `docs/81-ensayo.md`.
- **W4:** `README.md` y `ENTREGA.md` (textos del formulario y de la revisión de Deska).
- **W5:** «Ronda para agentes» con la identidad nueva y `panel-agents/COMO-USAR.md` para grabar.
- **W6:** revisión con ojos nuevos; arreglados los dos puntos que bloqueaban el video.
- **Después:** `setup_retell` corrido; la web abre en claro; el evento al conectar
  dice «Entró la llamada»; el MCP acepta el código en la dirección
  (`/mcp/<código>`) y ya está conectado en Claude Code y en Claude.ai.

## Falta de Bruno (en orden)

1. Railway: `ALLOWED_DEMO_NUMBERS` (lo imprime `preparar-video.mjs`),
   `MAX_CONCURRENT_CALLS` si son más de 5, un código para jueces en
   `ACCESS_CODES` (y pegarlo en `ENTREGA.md`), `CALLING_HOURS` que cubra la
   hora de grabación.
2. Copiar `referencias/ejemplos/familia.ejemplo.csv` a `familia.local.csv`,
   poner los números reales, correr `preparar-video.mjs` y mandar los WhatsApp.
3. Cargar `panel/` y `panel-agents/` en Deska («Cargar una carpeta»), probarlos
   en claro y oscuro y enviarlos a revisión con los textos de `ENTREGA.md`.
4. Ensayo con 2 números y toma completa según `docs/81-ensayo.md`.
5. Al final: regresar el número de Telnyx a la conexión de Dialmoose.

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

## Para seguir (en orden)

Cómo preparar la Mac: [docs/66-local.md](docs/66-local.md).

1. **Railway:** proyecto desde `bruno76n/Hackaton`, rama `main`, raíz
   `server/`, variables de `server/.env.example` y un dominio público
   (ideal `ronda-demo.up.railway.app`). Si sale otro, cambiarlo en
   `panel/panel.json` (`network`) y `panel/js/config.js`, y ponerlo en
   `PUBLIC_BASE_URL`. Detalle en `docs/60-despliegue.md`.
2. **Revisar el despliegue:** `bash scripts/probar-servidor.sh https://<dominio> <código>`
   tiene que salir todo con ✔.
3. **Retell** (con las llaves en `server/.env` y `PUBLIC_BASE_URL` apuntando
   a Railway): `uv run python -m app.voice.setup_retell`, luego
   `--import-number` y una `--test-call` a un número de `TEST_PHONE_NUMBERS`.
   Máximo 10 llamadas reales por sesión; anotarlas en la bitácora.
4. **Deska:** cargar `panel/` y `panel-agents/`, y probar lo que dice el
   reporte de F6 (`docs/41-panel-agentes.md` y `docs/80-entrega-y-video.md`):
   temas, «Probar una acción», una ronda real con 2 números de prueba.
5. **MCP:** `claude mcp add --transport http ronda https://<dominio>/mcp --header "X-Access-Code: <código>"`
   y el recorrido con «Ronda para agentes» (`panel-agents/COMO-USAR.md`).
6. **Enviar los dos paneles a revisión** (`docs/80-entrega-y-video.md`), con
   un código de acceso para quien revise.
7. **Video:** números del demo en `referencias/ejemplos/agenda-video.csv`,
   `node scripts/foto-agenda.mjs …` para la foto, y el guion de
   `docs/80-entrega-y-video.md`.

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
