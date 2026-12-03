@echo off
setlocal
cd /d "%~dp0"

REM Localiza uma instalacao de Python sem depender do caminho do computador original.
where py >nul 2>&1
if not errorlevel 1 (
    set "PY=py -3"
    goto python_found
)

where python >nul 2>&1
if not errorlevel 1 (
    set "PY=python"
    goto python_found
)

echo Python nao encontrado. Instale Python 3.10 ou superior e marque "Add Python to PATH".
pause
exit /b 1

:python_found
%PY% -c "import pypresence" >nul 2>&1
if errorlevel 1 (
    echo Instalando suporte ao Discord Rich Presence...
    %PY% -m pip install -r "%~dp0requirements-desktop.txt"
    if errorlevel 1 (
        echo Nao foi possivel instalar a dependencia do Discord.
        pause
        exit /b 1
    )
)

%PY% "%~dp0supercopa_pixel.py"
if errorlevel 1 pause
endlocal
