#!/bin/sh
# Instala lo que necesitan los scripts de cliente-a-proveedor (una sola vez por computadora).
# Uso: sh scripts/instalar.sh
set -e
AQUI="$(cd "$(dirname "$0")" && pwd)"
python3 -m pip install --user --quiet -r "$AQUI/requirements.txt"
# El PDF se genera con Google Chrome. Si no está instalado, Playwright baja su propio Chromium.
if [ -d "/Applications/Google Chrome.app" ] || command -v google-chrome >/dev/null 2>&1; then
  echo "Chrome encontrado: el PDF se genera con Chrome."
else
  python3 -m playwright install chromium
fi
echo "Listo: ya se pueden armar pedidos de cotización."
