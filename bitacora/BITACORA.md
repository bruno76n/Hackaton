# Bitácora

> **Qué cubre:** la memoria del proyecto. Si Claude Code pierde contexto,
> lee `ESTADO.md` y esta bitácora y sabe dónde va.
> **Cómo se usa:** ver [forma de trabajo](../docs/70-forma-de-trabajo.md).

## Sesiones

Una línea por parte terminada: fecha · fase · qué se hizo · commit.

- 2026-12-10 · — · Archivos de creación entregados por el chat de planeación.
- 2026-12-10 · F0 · Sesión en la nube: repo `bruno76n/Hackaton` (no `ronda`); `git push origin HEAD:main` funciona. Rama de la sesión: `claude/confident-faraday-372gir` (no se usa; todo va a `main`).
- 2026-12-10 · F0 · Esqueleto del servidor: config, esquema, pool, `/health`, `/v1/me`, acceso por código, CORS, errores en español, Dockerfile y `railway.json`. 6 pruebas en verde.

## Decisiones por revisar

Lo que Code decidió sin Bruno: qué opciones vio, cuál eligió y por qué.

- **Entorno de la nube:** la sesión arrancó en el entorno «Default» (red limitada, sin variables). Creé el entorno personal «Ronda» con estos dominios exactos (el creador no acepta comodines): `api.retellai.com`, `docs.retellai.com`, `deska.dev`, `api.telnyx.com`, `developers.telnyx.com`, `docs.railway.com`, `railway.com`, `backboard.railway.com`, `neon.com`. Falta agregar el host de Railway del servidor cuando exista (`<algo>.up.railway.app`).
- **Llave de Anthropic en la sesión:** no se puede poner como secreto de red para `api.anthropic.com` porque Claude Code usa ese mismo dominio. El lector se prueba contra Railway (donde vive `RONDA_ANTHROPIC_API_KEY`) o con la variable de entorno en el entorno «Ronda».
- **Railway:** Dockerfile en `server/` + `server/railway.json` (salud en `/health`, una réplica). Opciones: Railpack automático o Dockerfile; elegí Dockerfile porque el arranque con uv queda explícito. No pude construir la imagen aquí (no hay Docker corriendo); sí comprobé que `uv sync --frozen --no-dev` con Python 3.12 instala todo.
- **`DATABASE_URL` vacío** → el servidor usa `TEST_DATABASE_URL` (el Postgres local). Así `uv run uvicorn` funciona en la sesión sin más.
- **Columnas extra** respecto a `docs/11-datos.md`: `people.issues` (problemas de la fila, para la revisión), `people.requeued` (regresar a la cola una sola vez si Retell dice que no hay lugar) y `calls_log.task_id` (para borrar en cascada a los 7 días). Ya están en el documento.

## Falta de Bruno

Lo que solo Bruno puede dar. Se tacha cuando llega.

- [ ] Entorno «Ronda» en claude.ai/code: **ya lo creé con la red**; faltan las **variables** (Settings del entorno «Ronda» › Environment variables). Esta sesión no pudo pedir llaves por el formulario seguro. Las variables se cargan al reiniciar la sesión o en una sesión nueva con el entorno «Ronda»
- [ ] `DATABASE_URL` de Neon (solo en Railway)
- [ ] Proyecto en Railway (rama `main`) y su host público
- [ ] `RONDA_ANTHROPIC_API_KEY`
- [ ] `RETELL_API_KEY` y saldo
- [ ] Telnyx: usuario y contraseña SIP, número y México permitido
- [ ] `TEST_PHONE_NUMBERS` y `ALLOWED_DEMO_NUMBERS`
- [ ] `ACCESS_CODES`
- [ ] Deska instalado para cargar el panel

## Llamadas reales hechas

Fecha · número de prueba (últimos 4 dígitos) · para qué · resultado.

_(vacío)_
