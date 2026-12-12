# Trabajar en local

> **Qué cubre:** cómo seguir Ronda en la Mac de Bruno (con o sin Claude Code
> local): qué instalar, la base de pruebas, correr el servidor, las pruebas,
> el simulador, cargar los paneles en Deska y las reglas de git.
> **Se construye en:** después de F6, cuando el trabajo pasa de la nube a la Mac.
> **Se conecta con:** [la nube](65-nube.md) (lo mismo, en claude.ai/code),
> [despliegue](60-despliegue.md) (variables y comandos de Retell),
> [simulador](../scripts/simulador/LEEME.md).

## Qué hace falta

| Qué | Para qué | Cómo |
|---|---|---|
| git | el repositorio | ya viene en la Mac |
| uv (trae Python 3.12 o posterior) | el servidor y sus pruebas | `brew install uv` |
| PostgreSQL 16 | la base de pruebas y la del simulador | Docker (abajo) o `brew install postgresql@16` |
| Node 20 o posterior | solo el simulador en navegador y la foto de la agenda | `brew install node` |
| Deska 2.9.0 o posterior | cargar y enviar los dos paneles (el de agentes necesita esa versión) | la app de escritorio |

## Primera vez

```bash
git clone https://github.com/bruno76n/Hackaton.git
cd Hackaton
cd server && uv sync && cd ..
```

**Postgres con Docker** (lo más simple; usuario y contraseña `postgres`,
como en la nube):

```bash
docker run -d --name ronda-pg -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres:16
docker exec ronda-pg createdb -U postgres ronda_test
```

Con Postgres de Homebrew en lugar de Docker (`createdb ronda_test`), el
usuario es el de la Mac, no `postgres`. Las pruebas **no leen `server/.env`**:
la URL va en la terminal, y para el simulador en `SIM_DATABASE_URL`:

```bash
export TEST_DATABASE_URL=postgresql://$USER@localhost:5432/ronda_test
export SIM_DATABASE_URL=postgresql://$USER@localhost:5432/ronda_sim
```

Si el puerto 8000 ya lo usa otro proyecto, el simulador va en otro con
`SIM_PORT` (por ejemplo `SIM_PORT=8100`), y los recorridos se corren con la
misma variable.

**Variables:** `cp server/.env.example server/.env` y llena solo lo que
vayas a usar. El servidor lee ese archivo solo. Para trabajar en local deja
`DATABASE_URL` vacío: así usa la base local (`TEST_DATABASE_URL`) y no la de
Neon. `server/.env` nunca se sube (ya está en `.gitignore`).

**Para el simulador y la foto de la agenda** (una vez):

```bash
cd scripts && npm install && npx playwright install chromium && cd ..
```

## Cada vez

```bash
git pull                                   # traer lo último de main
cd server
uv run ruff check . && uv run ruff format --check .
uv run pytest                              # usa TEST_DATABASE_URL de la terminal (ronda_test)
uv run uvicorn app.main:app --reload       # servidor en http://127.0.0.1:8000
```

Sin llaves, el servidor arranca, pero no lee fotos ni llama. Para probar todo
de punta a punta sin llaves está el [simulador](../scripts/simulador/LEEME.md):
`bash scripts/simulador/arrancar.sh --limpio` y, en otra terminal, sus
recorridos.

## Lo que no se puede probar solo desde la Mac

- **Llamadas reales:** Retell manda las funciones y el webhook a
  `PUBLIC_BASE_URL`, que tiene que ser una dirección pública. Se prueban
  contra Railway, no contra el servidor local.
- **El panel dentro de Deska contra el servidor local:** el sandbox de Deska
  solo deja conectarse por https a los hosts de `network`. El panel «Ronda»
  se prueba en Deska contra Railway; el host está en `panel/panel.json` y en
  `panel/js/config.js` (los dos tienen que coincidir).
- El panel «Ronda para agentes» no usa red: se carga en Deska tal cual. Para
  el recorrido completo, el MCP de la tarea apunta a Railway.

Cuando Railway esté arriba: `bash scripts/probar-servidor.sh https://<dominio> <código>`.

## Cargar los paneles en Deska

Marketplace › Tuyos › Mis paneles › Crear un panel › «Cargar una carpeta»:
primero `panel/`, luego `panel-agents/`. Deska vuelve a leer la carpeta
cuando cambia, así que basta con `git pull`. Qué probar y cómo enviarlos a
revisión: [entrega y video](80-entrega-y-video.md) y
[panel para agentes](41-panel-agentes.md).

## Git en local

Las mismas reglas del proyecto ([forma de trabajo](70-forma-de-trabajo.md)):
commits chicos con mensaje en español, directo a `main`, `git pull --rebase`
antes de `git push origin main`. En la Mac no hay proxy, así que etiquetas y
`gh pr` sí funcionan, pero el proyecto no los usa. Nunca subas `.env`, llaves
ni fotos con números reales (`agenda-video.png` ya está ignorada).

## Claude Code en local

El mismo `CLAUDE.md` vale. Diferencias: `scripts/cloud-start.sh` no hace
nada fuera de la nube (y está bien); Postgres y las variables son los de esta
página; y la regla «no toques nada fuera del repositorio» incluye la Mac:
Claude no instala nada en ella sin que Bruno lo pida.
