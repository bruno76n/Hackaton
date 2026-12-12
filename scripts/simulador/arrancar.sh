#!/usr/bin/env bash
# Arranca todo lo que necesita el simulador, en primer plano, y lo apaga con
# Ctrl+C: el servidor de simulación (puerto 8000), el panel «Ronda» (5500) y el
# panel «Ronda para agentes» (5600) como sitios estáticos. Crea la base
# `ronda_sim` si falta. Con --limpio, borra antes los encargos de esa base.
#
# Uso (desde cualquier lugar): bash scripts/simulador/arrancar.sh [--limpio]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SIM_DB="${SIM_DATABASE_URL:-postgresql://postgres:postgres@localhost:5432/ronda_sim}"
ADMIN_DB="${SIM_DB%/*}/postgres"

if ! psql "$ADMIN_DB" -tAc "SELECT 1 FROM pg_database WHERE datname='ronda_sim'" | grep -q 1; then
  psql "$ADMIN_DB" -qc "CREATE DATABASE ronda_sim" && echo "Creé la base ronda_sim."
fi
if [ "${1:-}" = "--limpio" ] && psql "$SIM_DB" -tAc "SELECT to_regclass('tasks')" | grep -q tasks; then
  psql "$SIM_DB" -qc "TRUNCATE tasks CASCADE" 2>/dev/null && echo "Borré los encargos de ronda_sim."
fi

trap 'kill 0' EXIT
(cd "$ROOT/server" && uv run python ../scripts/simulador/servidor.py) &
(cd "$ROOT/panel" && python3 -m http.server 5500 --bind 127.0.0.1 >/dev/null 2>&1) &
(cd "$ROOT/panel-agents" && python3 -m http.server 5600 --bind 127.0.0.1 >/dev/null 2>&1) &

echo "Simulador: servidor en http://127.0.0.1:${SIM_PORT:-8000} (código demo-1234),"
echo "panel en http://127.0.0.1:5500 y panel para agentes en http://127.0.0.1:5600."
echo "Ctrl+C para apagar todo."
wait
