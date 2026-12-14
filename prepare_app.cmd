@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv-offline\Scripts\python.exe" (
  echo ERROR: Run install_offline.cmd first.
  exit /b 1
)
".venv-offline\Scripts\python.exe" -m app.chuan_bi
exit /b %errorlevel%
