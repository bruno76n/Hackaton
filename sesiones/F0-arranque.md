# F0: Arranque

> **Estado:** Pendiente.
> **Antes de empezar:** lee [forma de trabajo](../docs/70-forma-de-trabajo.md).
> Índice: [plan](PLAN.md).

## Depende de

Nada. Si faltan las cuentas de Neon o Railway, avanza todo lo local y
anótalo en «Falta de Bruno».

## Objetivo

El esqueleto del servidor corriendo en internet, con base de datos, acceso
por código y CORS listo para el panel. Todavía sin lógica de negocio.

## Qué se construye

0. **Sesión en la nube.** Correr `bash scripts/cloud-start.sh` y leer las
   reglas de git. Hacer un commit chico y `git push origin HEAD:main` para
   comprobar desde el principio que subir funciona; si falla, anotar el
   error exacto en «Falta de Bruno» (casi siempre es el acceso de la app de
   GitHub al repositorio).
   Leer: [la nube](../docs/65-nube.md).
1. **Repositorio.** Estructura de carpetas de la arquitectura (el
   `.gitignore`, `.claude/settings.json` y `scripts/cloud-start.sh` ya
   existen), `server/pyproject.toml` con uv, ruff y pytest configurados,
   `server/.env.example` completo.
   Leer: [arquitectura](../docs/10-arquitectura.md) (carpetas y stack),
   [despliegue](../docs/60-despliegue.md) (variables).
2. **Configuración.** `app/config.py` con todas las variables y sus valores
   por omisión, validadas con Pydantic, leídas de `os.environ` (y de
   `server/.env` solo si existe). `TEST_DATABASE_URL` por omisión apunta al
   Postgres local de la sesión. Un solo lugar.
   Leer: [seguridad y límites](../docs/50-seguridad-y-limites.md) (topes),
   [la nube](../docs/65-nube.md) (variables).
3. **Base de datos.** `db/schema.sql` con todas las tablas, `db/pool.py`
   (psycopg 3 async) y aplicar el esquema al arrancar.
   Leer: [datos](../docs/11-datos.md).
4. **App.** `main.py` con `/health`, CORS para `Origin: null` (permitir
   `*` y el encabezado `X-Access-Code`), dependencia de acceso que valida
   el código contra `access_codes` y `GET /v1/me`. Carga de
   `ACCESS_CODES` al arrancar. Formato de errores en español.
   Leer: [API](../docs/12-api.md) (reglas generales, `/health`, `/v1/me`).
5. **Despliegue.** Railway (raíz `server/`, una réplica) y Neon. Revisar en
   la documentación de Railway cómo arranca una app de Python con uv; si
   complica, `Dockerfile`.
   Leer: [despliegue](../docs/60-despliegue.md).
6. **Bitácora.** Crear la primera línea en `bitacora/BITACORA.md`.

## Pruebas

- Acceso: sin código → 401; código inválido → 401; código válido → 200.
- CORS: un `OPTIONS` con `Origin: null` y `X-Access-Code` responde con los
  encabezados correctos.

## Criterios de terminado

| Criterio | Cómo se demuestra |
|---|---|
| `/health` responde desde internet | `curl https://<host>/health` |
| `/v1/me` con un código válido responde y sin código da 401 | `curl` con y sin encabezado |
| Las tablas existen en Neon | El servidor de Railway arranca sin errores al aplicar el esquema (logs o `/health` con versión) |
| Subir a GitHub funciona desde la sesión | `git push origin HEAD:main` sin error |
| ruff y pytest en verde | Salida de los comandos |
