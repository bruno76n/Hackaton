# Bitácora

> **Qué cubre:** la memoria del proyecto. Si Claude Code pierde contexto,
> lee `ESTADO.md` y esta bitácora y sabe dónde va.
> **Cómo se usa:** ver [forma de trabajo](../docs/70-forma-de-trabajo.md).

## Sesiones

Una línea por parte terminada: fecha · fase · qué se hizo · commit.

- 2026-12-10 · — · Archivos de creación entregados por el chat de planeación.
- 2026-12-10 · F0 · Sesión en la nube: repo `bruno76n/Hackaton` (no `ronda`); `git push origin HEAD:main` funciona. Rama de la sesión: `claude/confident-faraday-372gir` (no se usa; todo va a `main`).
- 2026-12-10 · F0 · Esqueleto del servidor: config, esquema, pool, `/health`, `/v1/me`, acceso por código, CORS, errores en español, Dockerfile y `railway.json`. 6 pruebas en verde.
- 2026-12-10 · F1 · Lector con Claude (salida estructurada), archivos (foto, HEIC, Excel, CSV), revisión de teléfonos y endpoints de crear, ver y editar. Probado con un lector falso; el real espera la llave.
- 2026-12-10 · F2 · Horarios apartados (8 pruebas, 5 corridas seguidas en verde), despachador, funciones y webhook de Retell con firma, `voice/prompt.md` y `voice/setup_retell.py`. 83 pruebas en verde. Llamadas reales esperan llaves y números.
- 2026-12-10 · F3 · Panel `panel/` completo (acceso, nuevo, leyendo, revisar, en vivo, resultado, sondeo, recuperación al recargar, CSV con `deska.files.save`, aviso al terminar). Probado en Chromium con un SDK falso contra el servidor con voz simulada: de punta a punta, recarga a mitad de ronda, claro y oscuro. Falta cargarlo en Deska (Bruno).
- 2026-12-10 · F4 · Errores revisados en el panel con el simulador (archivo ilegible, sin texto, código inválido, sin conexión y su aviso que se quita al volver; fuera de horario y topes muestran el mensaje del servidor). README, `agenda-video.csv` limpia y 4 capturas en `panel/screenshots/` (borrador hecho con el simulador, 1560×1280). ruff y pytest en verde (83). El ensayo general con llamadas reales espera llaves y números.
- 2026-12-11 · F5 · Servidor MCP en `/mcp` (SDK oficial v2): `create_task`, `get_task`, `start_calls`, `wait_for_updates`, `cancel_task`, con la misma lógica que `/v1/` (vista y creación extraídas a `task_view.py` y `reading.create_from_list`). 3 pruebas por HTTP con el cliente oficial; 86 en verde. Demostrado con el simulador en modo legado y moderno: un agente crea, muestra, lanza y sigue la ronda, y el panel la ve en «Encargos recientes» y en vivo. Falta repetirlo con Claude Code y números reales.
- 2026-12-11 · F6 · Panel `panel-agents/` («Ronda para agentes», id `ronda-agentes`, permiso `agent`, `sdk` 8, sin red): `show_task`, `read_approval`, `update_rows`, `read_task`, `clear_task`; tablero en `deska.storage` con deshacer; aprobación en el lienzo con oferta para «Enviar a la tarea»; `COMO-USAR.md` y 4 capturas. En el MCP, `exclude_people` y `position` en `wait_for_updates` (87 pruebas). Probado con el simulador y un Deska falso que valida entradas y respuestas contra los esquemas: recorrido completo en claro y oscuro, sin permiso, MCP apagado y página oculta, sin errores. Falta cargarlo en Deska.
- 2026-12-11 · F6 · Sin llaves: `scripts/probar-servidor.sh` (revisa un servidor desplegado sin llamar: salud, código, CORS del panel, MCP y host del panel; probado contra el simulador), `scripts/foto-agenda.mjs` (la foto de libreta para el video desde un CSV, para ponerle los números del demo) y el guion del video en `docs/80`.
- 2026-12-12 · — · Para seguir en local: el simulador pasó del espacio temporal de la sesión al repositorio (`scripts/simulador/`: servidor con voz simulada, Deska falsos, recorridos del panel, del MCP y del panel para agentes, revisión del manifiesto, `arrancar.sh`), con Playwright local o global (`scripts/playwright.mjs`, `scripts/package.json`). Probados desde el repo: los cuatro recorridos en verde. Nueva guía `docs/66-local.md`, `CLAUDE.md` distingue nube y local, ESTADO con «Para seguir (en orden)». Corregido el nombre del repositorio (`bruno76n/Hackaton`) en `docs/60` y `docs/65`.
- 2026-12-12 · — · En la Mac, sistema real: Railway (`ronda-demo.up.railway.app`, versión 6c9d8d3) pasa `scripts/probar-servidor.sh` completo (corregido para el bash 3.2 de la Mac). `setup_retell`: LLM `llm_06e812dbda987da505de278b116f`, agente `agent_b69fff82c12da141a52740a487`, voz `11labs-Gaby`; número de Telnyx importado (termina en 0564) con TCP y `sip.telnyx.com`, `X-Telnyx-Username` en cada llamada. Lector real probado en local con `agenda-ejemplo.png`: 8 de 8 filas bien. En Railway el lector y la llamada esperan variables (ver «Falta de Bruno»).
- 2026-12-12 · — · Railway con variables nuevas (versión 4806645): lector real con `agenda-ejemplo.png` por la API, 8 de 8 filas bien (nombres, teléfonos, horas, motivos; marca a Pedro incompleto, a Diego sin teléfono y a Lucía repetida), 12 horarios. La llamada real no salió: el encargo por MCP con el número de Bruno sigue marcando `not_allowed_in_safe_mode`, así que el `TEST_PHONE_NUMBERS` de Railway no trae ese número (el de `server/.env` sí). Encargos de prueba cancelados; no se llamó a nadie.
- 2026-12-12 · — · Número de Bruno ya permitido en Railway. Encargo `a1898a88…` lanzado por MCP: la llamada no salió («El servicio de llamadas no está configurado»): Railway arrancó sin `RETELL_API_KEY` (en el log: «Falta RETELL_API_KEY: no se harán llamadas»). Retell no recibió nada. Reintento con `fa16aded…` (versión 9ed99bc): mismo resultado. Tercer intento `1d5f93d3…` (versión 4bb3be1): ya hay voz, pero Retell rechaza crear la llamada («La llamada no se pudo hacer»; no aparece en la lista de llamadas de Retell). En Retell, con las llaves locales, número, agente, LLM y troncal están bien ligados. Cuarto intento `e1ee6653…`: **primera llamada real** (36 s, `call_a6435fc0fb0da1f5ad5d11d9e4d`): voz, saludo, encargo y webhook bien; las cuatro funciones dieron 401 en Railway, así que quedó «Ver nota» y no `rescheduled`. Las herramientas en Retell traen el `FUNCTIONS_SECRET` de `server/.env`; el de Railway es otro. Con `FUNCTIONS_SECRET` corregido en Railway, quinto intento `3c6d082f…`: **llamada real de punta a punta** (38 s): Bruno pidió otro horario, el agente buscó, apartó y confirmó «lunes 14, 4:30 pm»; persona `rescheduled` («Movida»), eventos `call_started` → `slot_taken` → `task_done`, resumen «De 1: 1 movida» y el horario quedó tomado.
- 2026-12-12 · Rediseño v2 · Identidad nueva (Mona Sans, marcatextos), app web en `/` del mismo servidor con el mismo código del panel (`server/web/`, `scripts/sync-web.sh`, SDK web en `/__deska/sdk.js`), cinco pantallas reescritas (Revisar absorbe Leyendo), «Tus rondas», tema claro/oscuro, panel 0.2.0 e ícono nuevo; servidor con campos nuevos (`call_started_at`, «Contestó», etiquetas de horario, `request_text`, horario de llamadas). Revisión final con tres agentes (código, diseño, servidor) y arreglos. Railway (8c1998a) pasa `probar-servidor.sh` y la web entra con el código.
- 2026-12-12 · Cierre · W1 «Agregar a mi calendario» (`result.ics`), W2 llamada clave (respuestas `say`/`next`, dos opciones cercanas al horario ocupado, «lo más tarde», eventos por persona, recado de buzón por encargo, `escenario-video.mjs` en verde, en vivo cada 1 s), W3 paquete del video (`preparar-video.mjs`, `docs/81-ensayo.md`), W4 README y `ENTREGA.md`, W5 tablero para agentes (marcando/en llamada, `COMO-USAR.md` para grabar), W6 revisión con ojos nuevos y arreglos (halo rosa del horario ocupado en el tablero, «Terminamos.» antes de la lista, qué falta para leer). 106 pruebas en verde. `setup_retell` no se pudo correr desde la sesión (lo bloqueó el modo automático): lo corre Bruno.
- 2026-12-12 · Ajustes después del cierre · Web en claro por defecto; evento «Entró la llamada» (tablero para agentes con `answered`, 0.2.1); MCP con el código en la dirección para conectores de Claude en la web (probado en Railway y conectado por Bruno en Claude.ai).

## Decisiones por revisar

Lo que Code decidió sin Bruno: qué opciones vio, cuál eligió y por qué.

- 2026-12-12 · El evento al conectar dice «Entró la llamada», sin nombre (también conecta un buzón). El tablero para agentes ya no lo busca por texto: `wait_for_updates` manda `answered` por persona y el agente lo copia en `update_rows` (panel-agentes 0.2.1).
- 2026-12-12 · Al quitar a alguien en Revisar, otra persona bloqueada por teléfono repetido puede quedar habilitada sola (lo decide el servidor al revisar duplicados); no se cambió en el cierre.
- 2026-12-12 · En vivo ya no salta solo a la lista trabajada: se queda en «Terminamos.» con el tablero completo y el botón «Ver lista trabajada» (mejor cierre para el video).

- **Entorno de la nube:** la sesión arrancó en el entorno «Default» (red limitada, sin variables). Creé el entorno personal «Ronda» con estos dominios exactos (el creador no acepta comodines): `api.retellai.com`, `docs.retellai.com`, `deska.dev`, `api.telnyx.com`, `developers.telnyx.com`, `docs.railway.com`, `railway.com`, `backboard.railway.com`, `neon.com`. Falta agregar el host de Railway del servidor cuando exista (`<algo>.up.railway.app`).
- **Llave de Anthropic en la sesión:** no se puede poner como secreto de red para `api.anthropic.com` porque Claude Code usa ese mismo dominio. El lector se prueba contra Railway (donde vive `RONDA_ANTHROPIC_API_KEY`) o con la variable de entorno en el entorno «Ronda».
- **Railway:** Dockerfile en `server/` + `server/railway.json` (salud en `/health`, una réplica). Opciones: Railpack automático o Dockerfile; elegí Dockerfile porque el arranque con uv queda explícito. No pude construir la imagen aquí (no hay Docker corriendo); sí comprobé que `uv sync --frozen --no-dev` con Python 3.12 instala todo.
- **`DATABASE_URL` vacío** → el servidor usa `TEST_DATABASE_URL` (el Postgres local). Así `uv run uvicorn` funciona en la sesión sin más.
- **Lector con salida estructurada** (`messages.parse` con un modelo Pydantic) en vez de la herramienta `submit_task`: el modelo rechaza `tool_choice` forzado. `docs/20-lector.md` corregido.
- **Retell:** LLM `claude-5.5-haiku`, idioma `es-419`, voz en español elegida por `setup_retell.py` (`--list-voices` para cambiarla). Las funciones exigen firma de Retell **y** un secreto `?k=` (va en `query_params` de cada herramienta). El usuario de Telnyx viaja en `X-Telnyx-Username` por llamada (`custom_sip_headers`), porque la importación del número no tiene ese campo.
- **Columna `people.included`**: guarda la casilla «Llamar» de la revisión aparte de los problemas de la fila. En revisión, incluidas sin problemas = `queued`, el resto = `excluded`.
- **Resumen**: además de lo que pide `docs/31`, cuenta «no quieren llamadas», «con nota» y pendientes, para que siempre sume el total.
- **Panel `sdk: 1`** (no 7 como decía `docs/30`): la referencia dice que storage, files, on, setTitle y notify existen desde la 1. `category: productivity`. Host del servidor puesto como `ronda-demo.up.railway.app` en `panel.json` y `panel/js/config.js`: si Railway da otro, se cambia en los dos.
- **Panel, textos nuevos:** «Descartar encargo» en revisión, confirmación al detener, «{n} en espera» y título «Detenido». Anotados en `docs/31`.
- **Panel, en vivo:** «listas» cuenta todo estado final menos buzón y no contestó (esos van en «sin contestar»). Se sigue sondeando después de detener mientras haya llamadas en curso.
- **Capturas de `panel/screenshots/`**: salen de Chromium con un SDK falso y la voz simulada, no de Deska. Muestran solo el panel. Si Bruno prefiere capturas tomadas dentro de Deska, se reemplazan con el mismo nombre.
- **MCP con el SDK v2** (`MCPServer`, la versión actual en PyPI; `docs/40` no decía versión). Sin sesiones y con respuestas JSON. Va montado en `/` al final de la app: las rutas que nadie atiende ahora las responde `AccessGuard` con el mismo 404 en JSON.
- **MCP, `create_task`** acepta además `kind`, `goal_summary`, `agent_instructions` y `slot_minutes` opcionales: si el agente los manda (con `free_ranges`, aunque sea vacío) no se llama a Claude; si faltan y no hay llave de Anthropic, la herramienta lo dice.
- **MCP y `PUBLIC_BASE_URL`**: el SDK solo acepta peticiones cuyo `Host` esté en su lista; la armo con `PUBLIC_BASE_URL` + localhost. Si en Railway falta o no coincide con el dominio, el MCP responde 421.
- **Columnas extra** respecto a `docs/11-datos.md`: `people.issues` (problemas de la fila, para la revisión), `people.requeued` (regresar a la cola una sola vez si Retell dice que no hay lugar) y `calls_log.task_id` (para borrar en cascada a los 7 días). Ya están en el documento.
- **MCP, `exclude_people`** (nueva, no estaba en `docs/40`): sin ella el agente no podía dejar fuera a quien la persona quitó en el tablero. Hace lo mismo que destildar en «Revisar» (la lógica compartida quedó en `reading.edit_people`). `wait_for_updates` ahora regresa `position` para que el agente sepa qué fila del tablero actualizar.
- **Panel para agentes, esquemas:** `issue` es un solo código (el primero), no una lista, porque una lista dentro de cada persona pasaría de los 4 niveles que permite Deska. `update_rows` recibe el código de estado (`enum`) y el panel pone la etiqueta en español: así el esquema es más estrecho para la revisión.
- **Panel para agentes, descripciones en español** (resumen y acciones): la persona las lee al instalar. Las del MCP del servidor siguen en inglés.
- **Panel para agentes, aprobación:** además de guardarla para `read_approval`, se ofrece con `deska.agent.offer` («Enviar a la tarea»), porque algunos agentes leen el panel hasta el turno siguiente. «Cambiar la lista» retira la aprobación mientras no hayan empezado las llamadas.
- **Panel para agentes, `contributes.panel.size`** 720×620 (el de Ronda es 780×640) y el mismo ícono que Ronda.
- **Llamada real con horarios:** `--test-call` no lleva encargo ni horarios, así que no puede quedar `rescheduled`. La prueba se hace con un encargo creado por MCP en Railway con `kind`, `goal_summary`, `agent_instructions` y `free_ranges` (no necesita el lector) y se lanza con `start_calls`.

## Falta de Bruno

Lo que solo Bruno puede dar. Se tacha cuando llega.

- [ ] Entorno «Ronda» en claude.ai/code: **ya lo creé con la red**; faltan las **variables** (Settings del entorno «Ronda» › Environment variables). Esta sesión no pudo pedir llaves por el formulario seguro. Las variables se cargan al reiniciar la sesión o en una sesión nueva con el entorno «Ronda»
- [x] `DATABASE_URL` de Neon (solo en Railway)
- [x] Proyecto en Railway (rama `main`, carpeta `server/`) y su host público. Ideal: en Settings › Networking › Generate Domain, pedir `ronda-demo.up.railway.app` (es el que ya trae el panel); si sale otro, decírmelo
- [ ] Agregar ese host a la red del entorno «Ronda»
- [ ] `RONDA_ANTHROPIC_API_KEY`
- [x] `RETELL_API_KEY` y saldo
- [x] Telnyx: usuario y contraseña SIP, número y México permitido
- [ ] `TEST_PHONE_NUMBERS` y `ALLOWED_DEMO_NUMBERS`
- [x] `ACCESS_CODES`
- [x] `PUBLIC_BASE_URL` en Railway igual al dominio público (lo usan Retell y el MCP)
- [ ] Deska instalado para cargar los paneles (2.9.0 o posterior para «Ronda para agentes»)
- [x] En Railway: `RONDA_ANTHROPIC_API_KEY`, `RETELL_LLM_ID`, `RETELL_AGENT_ID` y `RETELL_VOICE_ID`
- [x] En Railway: el número de Bruno en `TEST_PHONE_NUMBERS`
- [x] En Railway: `RETELL_API_KEY`
- [x] En Railway: `FUNCTIONS_SECRET` igual al de `server/.env`

## Llamadas reales hechas

Fecha · número de prueba (últimos 4 dígitos) · para qué · resultado.

- 2026-12-12 03:51 · …8678 · mover la cita (encargo `e1ee6653…`) · contestó; funciones 401 por `FUNCTIONS_SECRET` distinto en Railway; quedó «Ver nota»
- 2026-12-12 03:57 · …8678 · mover la cita (encargo `3c6d082f…`) · `rescheduled` al lunes 14, 4:30 pm; eventos y resumen bien
