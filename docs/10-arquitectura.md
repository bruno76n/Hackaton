# Arquitectura

> **Qué cubre:** las piezas de Ronda, las carpetas, las capas, los
> adaptadores y cómo viaja un encargo entre ellas.
> **Se construye en:** F0 (esqueleto) y crece en cada fase.
> **Se conecta con:** [datos](11-datos.md), [API](12-api.md),
> [despliegue](60-despliegue.md), [principios](01-principios.md).

## Piezas

```
 ┌──────────────────────┐      HTTPS + X-Access-Code       ┌──────────────────────────────┐
 │ Panel «Ronda»        │ ───────────────────────────────► │ Servidor (FastAPI, Railway)  │
 │ (Deska, HTML/CSS/JS) │ ◄──── sondeo cada 2 s ────────── │                              │
 └──────────────────────┘                                  │  api/  core/  reader/        │
                                                           │  voice/  db/  dispatcher     │
 ┌──────────────────────┐   MCP (F5, opcional)             │                              │
 │ Agentes (Claude Code │ ───────────────────────────────► │  /mcp                        │
 │ en Deska, Claude…)   │                                  └───────┬───────────┬──────────┘
 └──────────────────────┘                                          │           │
                                                    Postgres (Neon)│           │ API de Anthropic
                                                                   ▼           ▼ (lector)
                                                           ┌────────────┐
                                                           │ Retell     │◄── funciones durante
                                                           │ (voz)      │    la llamada y webhooks
                                                           └─────┬──────┘    hacia el servidor
                                                                 │ SIP
                                                           ┌─────▼──────┐
                                                           │ Telnyx     │──► teléfonos reales
                                                           └────────────┘
```

- **Panel:** solo muestra y manda acciones. No guarda estado de negocio.
- **Servidor:** un solo proceso de FastAPI. Recibe archivos, corre el
  lector, guarda todo en Postgres, lanza las llamadas, atiende las funciones
  que Retell llama a mitad de la llamada y recibe los webhooks.
- **Retell:** el agente de voz. Un solo agente para todos los encargos; lo
  que cambia por persona viaja en variables dinámicas.
- **Telnyx:** la línea telefónica. Su número se importa a Retell por SIP.
- **Anthropic:** el modelo que lee la foto o el archivo y el encargo.
- **Neon:** Postgres administrado.

## Carpetas del repositorio

```
ronda/
├── CLAUDE.md  ESTADO.md  .gitignore
├── .claude/settings.json         # gancho de inicio que corre scripts/cloud-start.sh
├── scripts/cloud-start.sh        # prepara cada sesión en la nube (ver 65-nube.md)
├── docs/  sesiones/  bitacora/  referencias/
├── server/
│   ├── pyproject.toml            # dependencias (uv)
│   ├── Dockerfile                # o la config que pida Railway
│   ├── app/
│   │   ├── main.py               # crea la app, CORS, rutas, arranque y barrido
│   │   ├── config.py             # variables de entorno y límites (un solo lugar)
│   │   ├── core/                 # Python puro, sin frameworks
│   │   │   ├── states.py         # transiciones válidas de encargo y persona
│   │   │   ├── phones.py         # normalizar a E.164 y validar
│   │   │   ├── slots.py          # expandir rangos a horarios y etiquetas en español
│   │   │   ├── limits.py         # reglas de topes y horario permitido
│   │   │   ├── outcomes.py       # mapear resultados y motivos de fin a estados
│   │   │   ├── messages.py       # textos que arma el servidor (eventos, estados, errores)
│   │   │   └── models.py         # dataclasses neutras: CallEvent, FunctionCall, ReadResult…
│   │   ├── db/
│   │   │   ├── schema.sql        # tablas (se aplica al arrancar, idempotente)
│   │   │   ├── pool.py           # conexión (psycopg 3, async)
│   │   │   └── repo.py           # consultas, incluidas las atómicas de horarios
│   │   ├── reader/
│   │   │   ├── base.py           # interfaz Reader
│   │   │   ├── claude.py         # implementación con la API de Anthropic
│   │   │   └── files.py          # HEIC→JPG, redimensionar, Excel/CSV a texto
│   │   ├── voice/
│   │   │   ├── base.py           # interfaz VoiceProvider
│   │   │   ├── retell.py         # implementación con Retell
│   │   │   ├── prompt.md         # prompt del agente (un solo lugar)
│   │   │   └── setup_retell.py   # crea o actualiza el agente en Retell (idempotente)
│   │   ├── dispatcher.py         # lanza llamadas respetando simultáneas y topes
│   │   ├── reading.py            # de la lista leída (o la que trae un agente) a «por revisar»
│   │   ├── task_view.py          # la vista completa del encargo (panel y MCP)
│   │   ├── api/
│   │   │   ├── tasks.py          # endpoints del panel
│   │   │   ├── retell_functions.py  # funciones que Retell llama durante la llamada
│   │   │   └── retell_webhook.py    # eventos de fin y análisis de llamada
│   │   └── mcp_server.py         # MCP en /mcp (F5) y su puerta de acceso
│   └── tests/
├── panel/                        # panel «Ronda» para Deska (F3); detalle en 30-panel-deska.md
└── panel-agents/                 # panel «Ronda para agentes» (F6), sin red; detalle en 41-panel-agentes.md
```

## Capas del servidor

1. `core/` no importa nada del resto. Recibe datos simples y regresa datos
   simples.
2. `db/` sabe de SQL y nada de HTTP.
3. `reader/` y `voice/` hablan con servicios externos detrás de una
   interfaz. **Nada fuera de `voice/` importa algo de Retell.**
4. `dispatcher.py` usa `db/`, `core/` y la interfaz de `voice/`.
5. `api/` y `mcp_server.py` son la puerta: validan, llaman a lo de abajo y
   responden. No tienen lógica de negocio.

## Interfaces de los adaptadores

```python
# voice/base.py
class VoiceProvider(Protocol):
    async def start_call(self, *, to_number: str, variables: dict[str, str],
                         metadata: dict[str, str]) -> str: ...   # regresa call_id
    def verify_webhook(self, raw_body: bytes, headers: Mapping[str, str]) -> bool: ...
    def parse_call_event(self, payload: dict) -> CallEvent: ...   # tipo neutro
    def parse_function_call(self, payload: dict) -> FunctionCall: ...
    async def get_call(self, call_id: str) -> CallEvent: ...      # para el barrido

# reader/base.py
class Reader(Protocol):
    async def read(self, *, business_name: str, instructions_text: str,
                   file: PreparedFile | None, today: date, tz: str) -> ReadResult: ...
```

`CallEvent`, `FunctionCall` y `ReadResult` son dataclasses neutras definidas
en `core/models.py` (no en `voice/` ni en `reader/`).

## Procesos dentro del servidor

- **Lector:** corre como tarea de fondo de FastAPI al crear el encargo.
- **Despachador:** no es un proceso aparte. Se llama al aprobar un encargo y
  cada vez que termina una llamada (webhook). Lanza llamadas hasta llenar
  los lugares libres.
- **Barrido:** una tarea `asyncio` que corre cada 20 segundos desde el
  arranque. Libera horarios apartados vencidos, reconcilia llamadas que se
  quedaron en `calling` más de 6 minutos (pide la llamada a Retell) y vuelve
  a llamar al despachador por si algo se atoró.

Con una sola réplica en Railway esto basta. Si algún día hubiera varias, el
despachador ya es seguro porque toma a la siguiente persona con
`FOR UPDATE SKIP LOCKED` (ver [datos](11-datos.md)).

## Stack

| Pieza | Elección |
|---|---|
| Lenguaje del servidor | Python 3.12 |
| Framework | FastAPI + uvicorn |
| Dependencias | uv (`pyproject.toml`) |
| Base de datos | Postgres en Neon, con psycopg 3 (async) y SQL a mano, sin ORM |
| Validación | Pydantic v2 |
| Lector | API de Anthropic, modelo Claude Sonnet (`claude-sonnet-5-5`) |
| Voz | Retell (SDK oficial de Python `retell-sdk`) |
| Telefonía | Telnyx por SIP, importado a Retell |
| Imágenes | Pillow + pillow-heif |
| Excel | openpyxl |
| Pruebas y estilo | pytest + ruff |
| Panel | HTML, CSS y JS sin compilar, con el SDK de Deska |
| MCP (F5) | SDK oficial de MCP para Python, transporte HTTP |
| Hospedaje | Railway (servidor), Neon (base de datos) |
