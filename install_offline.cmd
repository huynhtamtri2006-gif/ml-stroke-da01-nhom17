@echo off
setlocal
cd /d "%~dp0"
if not exist "offline_packages\*.whl" (
  echo ERROR: Missing offline_packages wheel files. Extract the complete delivery bundle.
  exit /b 1
)
py -3.12 -c "import sys,struct; assert sys.version_info[:2] == (3,12) and struct.calcsize('P') == 8" >nul 2>&1
if errorlevel 1 (
  echo ERROR: Install Python 3.12 64-bit with Python Launcher first.
  exit /b 1
)
if not exist ".venv-offline\Scripts\python.exe" (
  py -3.12 -m venv .venv-offline
  if errorlevel 1 exit /b 1
)
".venv-offline\Scripts\python.exe" -c "import sys,struct; assert sys.version_info[:2] == (3,12) and struct.calcsize('P') == 8"
if errorlevel 1 exit /b 1
".venv-offline\Scripts\python.exe" -m pip install --no-index --find-links="%~dp0offline_packages" -r requirements.txt
if errorlevel 1 exit /b 1
".venv-offline\Scripts\python.exe" -m pip check
exit /b %errorlevel%
