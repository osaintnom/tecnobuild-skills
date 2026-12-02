#!/bin/sh
# Instala lo que necesitan los scripts de catálogos (una sola vez por computadora). Uso: sh scripts/instalar.sh
set -e
AQUI="$(cd "$(dirname "$0")" && pwd)"
python3 -m pip install --user --quiet -r "$AQUI/requirements.txt"
[ -d "/Applications/Google Chrome.app" ] || echo "Falta Google Chrome: instalalo para generar el PDF."
echo "Listo."
