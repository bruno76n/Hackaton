# Despliegue

> **Qué cubre:** dónde corre cada pieza, las variables de entorno, los
> comandos, cómo se configuran Retell y Telnyx, cómo se carga el panel y lo
> que tiene que poner Bruno.
> **Se construye en:** F0 (Railway y Neon), F2 (Retell y Telnyx), F3 (panel).
> **Se conecta con:** [arquitectura](10-arquitectura.md),
> [llamadas con Retell](21-llamadas-retell.md), [seguridad y límites](50-seguridad-y-limites.md),
> [panel de Deska](30-panel-deska.md).

## Dónde corre cada cosa

| Pieza | Dónde |
|---|---|
| Servidor | Railway, un servicio con raíz en `server/`, **una sola réplica**, despliegue automático al hacer push a `main` |
| Base de datos | Neon (Postgres), solo para el servidor desplegado. Las pruebas usan el Postgres local de la sesión en la nube (ver [la nube](65-nube.md)) |
| Construcción | Sesión de Claude Code en la nube (ver [la nube](65-nube.md)) |
| Voz | Retell |
| Línea | Telnyx, importada a Retell por SIP |
| Panel | Carpeta `panel/` cargada en Deska (y después publicada) |

Se despliega desde F0, antes de tener lógica: Retell necesita una URL
pública para las funciones y el webhook, y es más rápido probar contra
Railway que montar túneles.

En Railway: comando de inicio `uvicorn app.main:app --host 0.0.0.0 --port
$PORT` (o lo que indique su documentación para Python), revisión de salud
en `/health`. Verificar en la documentación de Railway cómo detecta Python
con `uv`; si da guerra, usar un `Dockerfile` simple.

## Variables de entorno (`server/.env.example`)

Todas van en Railway. En la sesión de la nube van solo las que dice
[la nube](65-nube.md) (sin `DATABASE_URL`). El código las lee de
`os.environ`; `server/.env` es opcional, solo para trabajar en local.

```bash
# Base de datos
DATABASE_URL=postgresql://...neon.../ronda?sslmode=require   # solo Railway
# Pruebas: si no está, config.py usa el Postgres local de la sesión
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ronda_test

# URL pública del servidor (para las funciones y el webhook de Retell)
PUBLIC_BASE_URL=https://ronda-demo.up.railway.app   # también es el host que acepta el MCP

# Lector (con prefijo RONDA_ para que Claude Code no la tome como su llave)
RONDA_ANTHROPIC_API_KEY=
READER_MODEL=claude-sonnet-5-5

# Voz
RETELL_API_KEY=
RETELL_LLM_ID=            # lo imprime setup_retell.py la primera vez
RETELL_AGENT_ID=          # ídem
RETELL_VOICE_ID=          # opcional; si está vacío, la que elija Code
RETELL_FROM_NUMBER=+52... # el número de Telnyx importado
FUNCTIONS_SECRET=         # aleatorio, largo

# Telnyx (solo para importar el número con el script)
TELNYX_SIP_USERNAME=
TELNYX_SIP_PASSWORD=
TELNYX_TERMINATION_URI=   # la que diga la guía de Retell para Telnyx

# Acceso y seguridad
ACCESS_CODES=bruno:XXXXXXXXXXXX,jueces:YYYYYYYYYYYY
DEMO_SAFE_MODE=true
TEST_PHONE_NUMBERS=+523300000000
ALLOWED_DEMO_NUMBERS=
CALLING_HOURS=08:00-21:00
BUSINESS_TZ=America/Mexico_City

# Topes (valores por omisión en config.py; ver seguridad y límites)
MAX_PEOPLE_PER_TASK=20
MAX_TASKS_PER_CODE_PER_DAY=10
MAX_CALLS_PER_DAY=150
MAX_CONCURRENT_CALLS=5
MAX_CONCURRENT_CALLS_GLOBAL=10
MAX_SLOTS_PER_TASK=40
MAX_UPLOAD_MB=10
HOLD_SECONDS=120
```

`.env` nunca se sube al repositorio (`.gitignore`).

## Comandos

```bash
bash scripts/cloud-start.sh               # al empezar cada sesión en la nube
cd server
uv sync                                   # instalar
uv run uvicorn app.main:app --reload      # servidor local
uv run ruff check . && uv run ruff format --check .
uv run pytest                             # usa TEST_DATABASE_URL
uv run python -m app.voice.setup_retell              # crear o actualizar agente y LLM
uv run python -m app.voice.setup_retell --import-number   # importar el número de Telnyx
uv run python -m app.voice.setup_retell --test-call +52...  # una llamada a un número de prueba
```

Para revisar un servidor ya desplegado sin llamar a nadie (salud, código,
CORS del panel, MCP y que el host coincida con `panel.json` y
`panel/js/config.js`):

```bash
bash scripts/probar-servidor.sh https://ronda-demo.up.railway.app <código>
```

## Lo que pone Bruno

Code no crea cuentas ni toca el tablero de ningún servicio. Bruno pone:

0. **GitHub y la nube:** el repositorio `bruno76n/Hackaton` con acceso para la
   app de Claude, y el entorno «Ronda» en claude.ai/code con su red y sus
   variables. Pasos exactos en [la nube](65-nube.md) («Lo que hace Bruno»).
1. **Neon:** un proyecto «ronda» y su `DATABASE_URL` (solo para Railway).
2. **Railway:** cuenta, nuevo proyecto desde el repositorio de GitHub,
   rama `main`, raíz `server/`, las variables de arriba y un dominio
   público (el que da Railway sirve). El host exacto va al `panel.json`.
3. **Anthropic:** una llave de API, como `RONDA_ANTHROPIC_API_KEY`.
4. **Retell:** cuenta, llave de API y saldo. En paralelo, iniciar la
   verificación para comprar números, como plan B.
5. **Telnyx:**
   - Una conexión SIP para salida, con autenticación por credenciales
     (usuario y contraseña).
   - Un perfil de salida que permita llamar a México.
   - Un número asignado a esa conexión. Mejor mexicano; si pide trámites
     que no salen hoy, uno de Estados Unidos sirve para el video.
   - Pasarle a Code usuario, contraseña y número; el script lo importa a
     Retell. La guía oficial de Retell para Telnyx dice qué URI y qué
     encabezado usar.
6. **Números:** los suyos en `TEST_PHONE_NUMBERS` y los de quienes van a
   contestar en el video en `ALLOWED_DEMO_NUMBERS`.
7. **Códigos de acceso** en `ACCESS_CODES`.
8. **Deska** 1.26.0 o posterior en la Mac, con su cuenta, para cargar y
   publicar el panel. Baja `panel/` del repositorio (`git pull` o
   «Download ZIP») cada vez que Code avise que cambió.

Si falta algo de esta lista, Code sigue con lo que no depende de eso y lo
anota en «Falta de Bruno» (`ESTADO.md` y la bitácora).
