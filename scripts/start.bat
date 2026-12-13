@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Environment not found. Run scripts\setup.bat first.
  exit /b 1
)
if not defined CATS_NEXT_PORT set "CATS_NEXT_PORT=8080"
echo Opening CATS Next at http://127.0.0.1:%CATS_NEXT_PORT%
".venv\Scripts\python.exe" app.py
exit /b %errorlevel%
