#!/bin/bash
# Prepara una sesión de Claude Code en la nube para trabajar Ronda.
# Por qué existe: cada sesión arranca en una máquina nueva, sin Postgres
# corriendo, sin dependencias instaladas y a veces sin nombre de git. Este
# script lo deja todo listo. Es idempotente: correrlo dos veces no hace daño.
# Lo corre el gancho de inicio (.claude/settings.json) y, si no corrió,
# Claude Code lo corre a mano al empezar (ver CLAUDE.md).

# Fuera de la nube no hace nada, para no tocar la Mac de Bruno.
if [ "$CLAUDE_CODE_REMOTE" != "true" ] && [ "$1" != "--force" ]; then
  echo "cloud-start: no es una sesión en la nube; no hago nada (usa --force para correrlo igual)."
  exit 0
fi

cd "${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}" || exit 0

echo "== cloud-start =="

# 1) Nombre y correo de git: sin ellos, git commit falla.
if [ -z "$(git config user.email)" ]; then
  git config user.name "Claude"
  git config user.email "noreply@anthropic.com"
  echo "git: configuré nombre y correo para este repositorio."
else
  echo "git: listo ($(git config user.name) <$(git config user.email)>)."
fi

# 2) Postgres local para las pruebas (viene instalado en la máquina, apagado).
if command -v pg_ctlcluster >/dev/null 2>&1 || command -v service >/dev/null 2>&1; then
  service postgresql start >/dev/null 2>&1 || true
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    runuser -u postgres -- psql -tAc "SELECT 1" >/dev/null 2>&1 && break
    sleep 1
  done
  runuser -u postgres -- psql -tAc "ALTER USER postgres PASSWORD 'postgres';" >/dev/null 2>&1
  if ! runuser -u postgres -- psql -tAc "SELECT 1 FROM pg_database WHERE datname='ronda_test'" | grep -q 1; then
    runuser -u postgres -- createdb ronda_test && echo "postgres: creé la base ronda_test."
  else
    echo "postgres: corriendo, base ronda_test lista."
  fi
else
  echo "postgres: no lo encontré; anótalo en la bitácora."
fi
export TEST_DATABASE_URL="${TEST_DATABASE_URL:-postgresql://postgres:postgres@localhost:5432/ronda_test}"
echo "TEST_DATABASE_URL=$TEST_DATABASE_URL"

# 3) Dependencias del servidor (solo cuando ya existe el proyecto de Python).
if [ -f server/pyproject.toml ]; then
  (cd server && uv sync --quiet) && echo "uv: dependencias del servidor instaladas." \
    || echo "uv: falló uv sync; revisa la salida de 'cd server && uv sync'."
else
  echo "uv: todavía no existe server/pyproject.toml (se crea en F0)."
fi

# 4) Variables que faltan en el entorno de la nube (no imprime valores).
faltan=""
for v in RONDA_ANTHROPIC_API_KEY RETELL_API_KEY PUBLIC_BASE_URL ACCESS_CODES \
         TEST_PHONE_NUMBERS FUNCTIONS_SECRET TELNYX_SIP_USERNAME \
         TELNYX_SIP_PASSWORD TELNYX_TERMINATION_URI RETELL_FROM_NUMBER; do
  [ -z "${!v}" ] && faltan="$faltan $v"
done
if [ -n "$faltan" ]; then
  echo "Faltan en el entorno de la nube:$faltan"
  echo "(Sigue con lo que no dependa de ellas y anótalas en «Falta de Bruno».)"
else
  echo "Variables: todas presentes."
fi

echo "== listo =="
exit 0
