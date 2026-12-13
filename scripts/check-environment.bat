@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Missing .venv. Run scripts\setup.bat first.
  exit /b 1
)
".venv\Scripts\python.exe" -c "import sys; assert (3, 12) <= sys.version_info[:2] < (3, 15), 'Python 3.12-3.14 required'; import flask, dbfread; from app import create_app; app=create_app(); print('Python:', sys.version.split()[0]); print('Modules:', len(app.extensions['cats_module_registry'].modules)); print('Environment OK')"
exit /b %errorlevel%
