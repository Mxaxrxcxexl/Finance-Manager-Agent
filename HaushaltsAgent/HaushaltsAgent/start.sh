#!/bin/bash
# Startskript fuer macOS/Linux - Aequivalent zu start.bat (Windows).
#
# Legt bei Bedarf eine virtuelle Umgebung (.venv) an, installiert die
# Abhaengigkeiten aus requirements.txt und startet den Finance-Manager-
# Server. server.py oeffnet danach automatisch den Browser unter
# http://127.0.0.1:8765/.

set -e
cd "$(dirname "$0")"

PYTHON_CMD=""

if command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_CMD="python"
fi

if [ -z "$PYTHON_CMD" ]; then
    echo "Fehler: Python wurde nicht gefunden."
    echo ""
    echo "Bitte Python 3 installieren, z. B.:"
    echo "  - macOS: brew install python3 (oder https://www.python.org/downloads/)"
    echo "  - Linux: ueber den Paketmanager der Distribution (z. B. apt install python3 python3-venv)"
    echo ""
    read -r -p "Enter druecken zum Beenden..."
    exit 1
fi

if [ ! -d .venv ]; then
    echo "Erstelle virtuelle Umgebung in .venv ..."
    "$PYTHON_CMD" -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

echo "Installiere/aktualisiere Abhaengigkeiten..."
pip install -r requirements.txt --quiet

echo ""
echo "Starte Finance Manager ..."
echo "Im Browser oeffnet sich automatisch http://127.0.0.1:8765/"
echo "Zum Beenden dieses Fenster mit Strg+C schliessen."
echo ""

python server.py

read -r -p "Server beendet. Enter druecken zum Schliessen..."
