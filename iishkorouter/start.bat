@echo off
setlocal
title iishkoRouter v3.9 - Self-Hosted $0 AI Gateway (@AlStack)
cd /d "%~dp0"

echo.
echo   ============================================================
echo    iishkoRouter v3.9 - Self-Hosted $0 AI Gateway (@AlStack)
echo   ============================================================
echo.

where python >nul 2>&1
if errorlevel 1 (
  echo [!] Python 3.10+ not found in PATH. Install from https://python.org
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo [*] Creating virtual environment...
  python -m venv .venv
)

echo [*] Installing/verifying dependencies...
.venv\Scripts\pip.exe install --quiet -r requirements.txt

echo [*] Launching iishkoRouter on http://127.0.0.1:20128/ ...
start "" "http://127.0.0.1:20128/"
.venv\Scripts\python.exe cli.py start --port 20128
pause
