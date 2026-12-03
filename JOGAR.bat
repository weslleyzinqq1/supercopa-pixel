@echo off
cd /d "%~dp0"
set "PY=C:\Users\Don Renato\AppData\Local\Python\pythoncore-3.14-64\python.exe"
"%PY%" -c "import pypresence" >nul 2>&1
if errorlevel 1 (
  echo Instalando suporte ao Discord Rich Presence...
  "%PY%" -m pip install -r "%~dp0requirements-desktop.txt"
)
"%PY%" "%~dp0supercopa_pixel.py"
if errorlevel 1 pause
