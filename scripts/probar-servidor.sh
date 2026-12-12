#!/usr/bin/env bash
# Prueba rápida de un servidor de Ronda ya desplegado (o el local), sin hacer
# ninguna llamada ni crear encargos: salud, código de acceso, CORS para el
# panel (origen "null" del sandbox de Deska), el MCP con sus herramientas y que
# el host del panel coincida con el servidor. Sirve para saber en un minuto si
# Railway quedó bien antes de cargar el panel en Deska.
#
# Uso: bash scripts/probar-servidor.sh https://ronda-demo.up.railway.app <código>
set -uo pipefail

BASE="${1:?Falta la dirección del servidor, por ejemplo https://ronda-demo.up.railway.app}"
CODE="${2:?Falta un código de acceso de ACCESS_CODES}"
BASE="${BASE%/}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FAILED=0

ok() { echo "  ✔ $1"; }
bad() { echo "  ✘ $1"; FAILED=1; }
json() { python3 -c "import json,sys; d=json.load(sys.stdin); print($1)" 2>/dev/null; }

echo "Servidor: $BASE"

echo "1. Salud"
body=$(curl -s --max-time 15 "$BASE/health")
[ "$(echo "$body" | json 'd["ok"]')" = "True" ] && ok "responde /health (versión $(echo "$body" | json 'd["version"]'))" || bad "/health no responde bien: $body"

echo "2. Código de acceso"
body=$(curl -s --max-time 15 -H "X-Access-Code: $CODE" "$BASE/v1/me")
label=$(echo "$body" | json 'd["label"]')
if [ -n "$label" ]; then
  ok "el código entra como «${label}»"
  [ "$(echo "$body" | json 'd["safe_mode"]')" = "True" ] && ok "modo seguro encendido" || bad "modo seguro APAGADO (DEMO_SAFE_MODE)"
  echo "    horario de llamadas: $(echo "$body" | json 'd["calling_hours"]')"
else
  bad "el código no entra: $body"
fi
code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 15 -H "X-Access-Code: no-existe" "$BASE/v1/me")
[ "$code" = "401" ] && ok "un código inválido recibe 401" || bad "un código inválido recibe $code (se esperaba 401)"

echo "3. CORS para el panel (origen null)"
allow=$(curl -s -D - -o /dev/null --max-time 15 -X OPTIONS "$BASE/v1/me" \
  -H "Origin: null" -H "Access-Control-Request-Method: GET" \
  -H "Access-Control-Request-Headers: x-access-code" | tr -d '\r' | grep -i '^access-control-allow-origin:' | cut -d' ' -f2)
[ -n "$allow" ] && ok "permite el origen del panel ($allow)" || bad "no responde CORS al panel"

echo "4. MCP"
body=$(curl -s --max-time 15 -X POST "$BASE/mcp" -H "X-Access-Code: $CODE" \
  -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -H "MCP-Protocol-Version: 2025-06-18" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}')
tools=$(echo "$body" | json '" ".join(sorted(t["name"] for t in d["result"]["tools"]))')
if [ -n "$tools" ]; then
  ok "herramientas: $tools"
else
  bad "el MCP no responde bien (si es 421, PUBLIC_BASE_URL no coincide con el dominio): ${body:0:200}"
fi

echo "5. El panel apunta a este servidor"
host="${BASE#*://}"
grep -q "\"$host\"" "$ROOT/panel/panel.json" && ok "panel/panel.json trae $host en network" || bad "panel/panel.json no trae $host en network"
grep -q "$BASE" "$ROOT/panel/js/config.js" && ok "panel/js/config.js usa $BASE" || bad "panel/js/config.js no usa $BASE"

echo
[ "$FAILED" = 0 ] && echo "Todo bien." || echo "Hay algo que corregir (arriba, con ✘)."
exit "$FAILED"
