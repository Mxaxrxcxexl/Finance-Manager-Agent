@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

rem Auf vielen Windows-Rechnern zeigt "python" auf einen Microsoft-Store-
rem Platzhalter, der nur den Store oeffnet, statt Python zu starten.
rem Deshalb zuerst den Python-Launcher "py" probieren, dann "python".

set "PYTHON_CMD="

py -3 --version >nul 2>nul
if not errorlevel 1 set "PYTHON_CMD=py -3"

if not defined PYTHON_CMD (
    python --version >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=python"
)

if not defined PYTHON_CMD (
    echo Fehler: Python wurde nicht gefunden.
    echo.
    echo Vermutlich zeigt "python" nur auf einen Microsoft-Store-Platzhalter.
    echo Loesung 1 ^(empfohlen^):
    echo   Windows-Einstellungen oeffnen, dann:
    echo   Apps ^> Erweiterte App-Einstellungen ^> Ausfuehrungsaliase
    echo   und "App-Installer python.exe" sowie "python3.exe" deaktivieren.
    echo.
    echo Loesung 2:
    echo   Python von https://www.python.org/downloads/ installieren und
    echo   beim Setup "Add python.exe to PATH" anhaken.
    echo.
    pause
    exit /b 1
)

if not exist .venv (
    echo Erstelle virtuelle Umgebung in .venv ...
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 (
        echo Fehler beim Erstellen der virtuellen Umgebung.
        pause
        exit /b 1
    )
)

call .venv\Scripts\activate.bat

echo Installiere/aktualisiere Abhaengigkeiten...
pip install -r requirements.txt --quiet

echo.
echo Starte Finance Manager ...
echo Im Browser oeffnet sich automatisch http://127.0.0.1:8765/
echo Zum Beenden dieses Fenster mit Strg+C schliessen.
echo.

python server.py

pause
