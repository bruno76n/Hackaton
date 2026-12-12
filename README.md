# Ronda

Le das a Ronda una lista de personas y un encargo, y un agente de voz les
llama a todos al mismo tiempo, resuelve cada caso y te regresa la lista
trabajada. Vive como panel en el lienzo de [Deska](https://deska.dev).

**La historia:** la doctora amaneció enferma y tiene ocho pacientes hoy.
La recepcionista le toma foto a la agenda, la suelta en Ronda y escribe
«La doctora no viene hoy. Pásalos al jueves o viernes en la tarde, de 4 a
7». Revisa la lista que leyó Ronda, toca «Llamar» y mira cómo se llena:
quién confirmó, quién pasó al jueves a las 5, quién no contestó. Al final
guarda la lista para Excel.

![Ronda en vivo](panel/screenshots/3-en-vivo.png)

## Cómo instalar el panel

**Mientras Deska revisa el panel:**

1. Descarga o clona este repositorio.
2. En Deska: Marketplace › Tuyos › Mis paneles › Crear un panel › «Cargar
   una carpeta» y elige la carpeta `panel/`.
3. Abre el panel en el lienzo y escribe el código de acceso del demo.

**Cuando Deska lo apruebe:** busca «Ronda» en Descubrir e instálalo.

## Usarlo desde un agente (MCP)

Ronda también es un servidor MCP en `/mcp`, con el mismo código de acceso.
Un agente (por ejemplo, Claude Code en la terminal o dentro de Deska) puede
crear una ronda, mostrarte la lista, lanzar las llamadas cuando digas que sí y
seguir el avance. El encargo aparece también en el panel.

```bash
claude mcp add --transport http ronda https://ronda-demo.up.railway.app/mcp \
  --header "X-Access-Code: <tu código>"
```

Luego pídele, por ejemplo: «Crea una ronda para el Consultorio Ruiz con estas
2 personas y confírmales la cita de mañana». Herramientas: `create_task`,
`get_task`, `exclude_people`, `start_calls` (siempre después de que confirmes),
`wait_for_updates` y `cancel_task`. Detalle en [docs/40-mcp.md](docs/40-mcp.md).

### El tablero «Ronda para agentes»

Un segundo panel, en `panel-agents/`, sin red: un tablero en el lienzo que
llena tu agente. El agente crea la ronda con el MCP y la muestra ahí; tú
quitas a quien no quieras llamar y apruebas en el tablero; el agente lanza
las llamadas y el tablero se va llenando hasta el resumen. Se carga igual que
el otro (carpeta `panel-agents/`) y a tu agente le das
[panel-agents/COMO-USAR.md](panel-agents/COMO-USAR.md). Detalle en
[docs/41-panel-agentes.md](docs/41-panel-agentes.md).

![Ronda para agentes, por aprobar](panel-agents/screenshots/1.png)

## Cómo funciona por dentro

1. El **panel** (HTML, CSS y JS sin compilar) manda la foto, el Excel o el
   CSV y el encargo al servidor, y sondea cada 2 segundos.
2. El **servidor** (FastAPI en Railway, Postgres en Neon) es la única
   fuente de verdad.
3. **Claude** lee la lista y el encargo y los convierte en personas,
   horarios libres e instrucciones para la llamada.
4. **Retell** hace las llamadas (línea de Telnyx). A mitad de la llamada
   pide horarios, aparta uno y lo confirma; ningún horario se da dos veces.
5. Cada resultado llega al panel en vivo, y al final se guarda en CSV.

```
Panel (Deska) ──HTTPS──► Servidor (FastAPI) ──► Claude (lee la lista)
      ▲                        │   ▲
      └── sondeo cada 2 s ─────┘   └── funciones y webhooks ── Retell ── Telnyx
                               │
                           Postgres
```

Más detalle en [docs/10-arquitectura.md](docs/10-arquitectura.md).

## Correr tu propio servidor

Variables en [`server/.env.example`](server/.env.example) (explicadas en
[docs/60-despliegue.md](docs/60-despliegue.md)).

```bash
cd server
uv sync
uv run uvicorn app.main:app --reload                       # servidor local
uv run pytest                                              # pruebas (Postgres en TEST_DATABASE_URL)
uv run python -m app.voice.setup_retell                    # crear o actualizar el agente en Retell
uv run python -m app.voice.setup_retell --import-number    # importar el número de Telnyx a Retell
```

Para trabajar en tu máquina (Postgres de pruebas, variables, cargar los
paneles) sigue [docs/66-local.md](docs/66-local.md). Para probar todo sin
llaves ni llamadas reales está el [simulador](scripts/simulador/LEEME.md).

En Railway: proyecto desde este repositorio, rama `main`, carpeta raíz
`server/` (trae su `Dockerfile` y `railway.json`). El host público va en
`panel/panel.json` (`network`) y en `panel/js/config.js`.

## Límites del demo

- **Modo seguro** (`DEMO_SAFE_MODE=true`): solo se llama a los números de
  `TEST_PHONE_NUMBERS` y `ALLOWED_DEMO_NUMBERS`.
- Se entra con un **código de acceso** (`ACCESS_CODES`); cada código solo
  ve sus encargos.
- Topes: 20 personas por encargo, 10 encargos por código al día, 150
  llamadas al día, 5 llamadas a la vez, y solo en el horario permitido
  (`CALLING_HOURS`, por defecto 8:00 a 21:00, hora de la Ciudad de México).
- Los encargos se borran a los 7 días.

---

Hecho para el Deskathon 2026 por Bruno Ortiz.
