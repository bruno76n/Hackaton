#!/usr/bin/env bash
# Copia el panel (panel/) a server/web/ para que Railway sirva la app web: Railway
# construye desde server/ y no ve panel/. Lo único propio de server/web/ es el
# SDK web (__deska/sdk.js), que no se toca. Correr antes de cada commit que
# cambie panel/; una prueba falla si la copia no es exacta.
#
# Uso (desde cualquier lugar): bash scripts/sync-web.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WEB="$ROOT/server/web"
mkdir -p "$WEB"
for item in index.html css js fonts assets; do
  rm -rf "${WEB:?}/$item"
  cp -R "$ROOT/panel/$item" "$WEB/$item"
done
echo "Copié panel/ a server/web/ (index.html, css, js, fonts, assets)."
