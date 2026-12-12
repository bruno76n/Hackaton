# Trabajar en la nube

> **Qué cubre:** cómo se trabaja Ronda en una sesión de Claude Code en la
> nube (claude.ai/code): entorno, red, variables, Postgres de pruebas,
> reglas de git que evitan los errores de permisos, y qué hace Bruno desde
> su Mac.
> **Se construye en:** todas las fases.
> **Se conecta con:** [despliegue](60-despliegue.md), [forma de trabajo](70-forma-de-trabajo.md),
> [CLAUDE.md](../CLAUDE.md).

Bruno trabaja este proyecto en la nube porque su Mac está ocupada con
Dialmoose. Cada sesión corre en una máquina virtual con Ubuntu que clona el
repositorio de GitHub. Ya trae Python con uv, ruff y pytest, Node, Docker,
**PostgreSQL 16**, git y `gh`.

## Al empezar cada sesión

```bash
bash scripts/cloud-start.sh
```

Es idempotente. Si el gancho de inicio de `.claude/settings.json` ya lo
corrió, no pasa nada por correrlo otra vez. Hace esto:
1. Revisa que git tenga nombre y correo para los commits.
2. Arranca el Postgres de la máquina y crea la base `ronda_test`.
3. Instala las dependencias del servidor con `uv sync` (si ya existe
   `server/pyproject.toml`).
4. Imprime qué variables de entorno faltan.

## Git: reglas para no tener problemas de permisos

En la nube, git pasa por un proxy de GitHub que pone las credenciales por
fuera de la máquina. Ese proxy **rechaza** algunas cosas, y de ahí salen los
errores de «no me deja subir»:

| Qué | Regla |
|---|---|
| Etiquetas (`git tag`, `git push --tags`) | **No se usan.** El proxy rechaza todo lo que no sea una rama |
| Borrar ramas en GitHub | No se hace. El proxy lo rechaza |
| `gh pr create`, `gh pr …`, `gh issue …` | No funcionan: usan GraphQL y el proxy responde 403. Si hace falta un PR, `gh api repos/bruno76n/Hackaton/pulls -f title=… -f head=… -f base=main` |
| A qué rama se sube | A `main`, con `git push origin HEAD:main`. Si la sesión trabaja en una rama propia (`claude/…`) y subir a `main` falla, se sube a esa rama y se anota su nombre en la bitácora para que Bruno apunte Railway ahí |
| `.env` y llaves | Nunca se suben. Ya están en `.gitignore` |
| Archivos grandes | Nada de binarios pesados, videos ni `node_modules` en el repositorio |
| Antes de subir | `git pull --rebase origin main` para no chocar con cambios de Bruno |
| Si `git push` falla | Leer el error completo y anotarlo. Si dice que no hay permiso, es la instalación de la app de GitHub (le toca a Bruno). No reintentar en bucle |

Sube seguido: si la máquina de la sesión se recicla después de estar
inactiva, lo que no se subió se puede perder.

## Base de datos para pruebas

Las pruebas usan **el Postgres local de la máquina**, nunca Neon:

```
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ronda_test
```

`cloud-start.sh` lo deja listo. La base de Neon solo la usa el servidor
desplegado en Railway (el esquema se aplica solo al arrancar), así que la
sesión no necesita conectarse a Neon.

## Variables de entorno de la sesión

Se ponen en el entorno de la nube (ver «Lo que hace Bruno» abajo), no en
un archivo. El código las lee de `os.environ`; `server/.env` es opcional y
solo para trabajar en local.

| Variable | Para qué la usa la sesión |
|---|---|
| `RONDA_ANTHROPIC_API_KEY` | Probar el lector con la foto de ejemplo. Lleva el prefijo `RONDA_` para que Claude Code no la confunda con su propia llave |
| `RETELL_API_KEY` | Correr `setup_retell.py` (crear el agente, importar el número, llamadas de prueba) |
| `TELNYX_SIP_USERNAME`, `TELNYX_SIP_PASSWORD`, `TELNYX_TERMINATION_URI` | Importar el número a Retell |
| `RETELL_FROM_NUMBER` | El número importado |
| `PUBLIC_BASE_URL` | Para que el agente apunte a Railway y para probar la API desplegada |
| `FUNCTIONS_SECRET` | El mismo que en Railway |
| `ACCESS_CODES` | Para probar la API desplegada con `curl` |
| `TEST_PHONE_NUMBERS` | Los números de Bruno para las llamadas de prueba |
| `TEST_DATABASE_URL` | Opcional; si no está, se usa la local de arriba |

`DATABASE_URL` (Neon) **no** va en la sesión: solo en Railway.

## Red

El entorno de la nube decide a qué sitios puede salir la sesión. Por
omisión («Limited») solo deja registros de paquetes, GitHub y Anthropic, y
bloquearía Retell, Railway y Telnyx. Si una petición falla con
`CONNECT tunnel failed, response 403`, es la red del entorno: anotarlo en
«Falta de Bruno» con el dominio exacto que falló.

## Lo que hace Bruno (una sola vez)

1. **Repositorio:** crear en GitHub el repositorio privado
   `bruno76n/Hackaton` y, si la app de Claude en GitHub está instalada solo
   para algunos repositorios, **agregarle `ronda`** (GitHub › Settings ›
   Applications › Claude › Configure › Repository access). Sin eso, la
   sesión no puede subir cambios.
2. **Entorno de la nube** nuevo, llamado «Ronda», en claude.ai/code:
   - **Network access:** «Full» (lo más simple para el hackathon), o
     «Limited» con «Allow package managers» y estos dominios en «Allowed
     domains»:
     ```
     api.retellai.com
     *.retellai.com
     *.up.railway.app
     *.railway.app
     api.telnyx.com
     *.telnyx.com
     deska.dev
     ```
   - **Environment variables:** las de la tabla de arriba, en formato
     `.env`. Como el entorno es solo suyo, nadie más las ve.
   - **Setup script:** vacío. Todo lo necesario ya viene instalado.
3. **Sesión:** abrir claude.ai/code, elegir el repositorio `ronda` y el
   entorno «Ronda», modo de permisos automático, y pegar el prompt de
   arranque.
4. **Railway:** conectar el repositorio con la rama `main` (o la que diga
   la bitácora).

## Lo que no se puede hacer desde la nube

- **Cargar el panel en Deska:** Deska corre en la Mac de Bruno. Para
  probarlo, Bruno baja la carpeta `panel/` (`git pull` o «Download ZIP» en
  GitHub) y la carga en Deska. Code deja el panel listo y le pide capturas.
- **Contestar llamadas:** las pruebas que necesitan que Bruno conteste se
  dejan listas con el comando exacto.
- **Tocar Railway, Neon, Retell o Telnyx en sus tableros.** Todo lo que sea
  configuración se hace con los scripts del repositorio o lo hace Bruno.
