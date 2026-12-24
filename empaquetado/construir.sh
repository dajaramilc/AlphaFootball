#!/usr/bin/env bash
# Construye el ejecutable de Linux en dist/AlphaFootball/.  Uso: empaquetado/construir.sh
# Python: la variable PYTHON, si no env/bin/python, si no python3 (con requirements.txt y PyInstaller).
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."

PY="${PYTHON:-}"
if [ -z "$PY" ]; then
    if [ -x env/bin/python ]; then PY=env/bin/python; else PY=python3; fi
fi
if ! "$PY" -c 'import PyInstaller, pygame' 2>/dev/null; then
    echo "Faltan dependencias: $PY -m pip install -r requirements.txt pyinstaller" >&2
    exit 1
fi

"$PY" -m PyInstaller --noconfirm --distpath dist --workpath build empaquetado/AlphaFootball.spec
cp empaquetado/instalar_linux.sh empaquetado/AlphaFootball.desktop dist/AlphaFootball/
echo "Listo: dist/AlphaFootball/AlphaFootball"
echo "Para verlo en el menú de aplicaciones: dist/AlphaFootball/instalar_linux.sh"
