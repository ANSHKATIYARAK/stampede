@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Setting up. This needs the internet once.
  py -3 -m venv .venv 2>nul || python -m venv .venv
)
.venv\Scripts\python.exe -c "import segno" 2>nul || .venv\Scripts\python.exe -m pip install -q segno 2>nul
.venv\Scripts\python.exe -c "import segno" 2>nul || (
  echo Setup failed. Install Python 3.12 from python.org, connect to the internet and try again.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m stampede.server --lan %*
pause
