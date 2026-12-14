@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv-offline\Scripts\python.exe" (
  echo ERROR: Run install_offline.cmd first.
  exit /b 1
)
echo Open http://127.0.0.1:8001/ in your browser. Press Ctrl+C here to stop.
".venv-offline\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8001
exit /b %errorlevel%
