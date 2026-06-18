#!/bin/bash
# Doppelklick-Startskript fuer macOS (Terminal.app fuehrt .command-Dateien
# beim Doppelklick aus). Ruft start.sh im selben Ordner auf.

cd "$(dirname "$0")"
exec ./start.sh
