@echo off
setlocal
cd /d "%~dp0.."
if exist ".venv\Scripts\python.exe" goto install
py -3.12 -m venv .venv >nul 2>&1
if not errorlevel 1 goto install
py -3 -m venv .venv >nul 2>&1
if not errorlevel 1 goto install
python -m venv .venv
if errorlevel 1 (
  echo Python 3.12 or newer is required. Install Python and run setup.bat again.
  exit /b 1
)
:install
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
call "%~dp0check-environment.bat"
exit /b %errorlevel%
