@echo off
setlocal

if not exist "%~dp0AtualizarPlanilhas.exe" (
    echo Nao foi encontrado AtualizarPlanilhas.exe nesta pasta.
    echo Solicite ao responsavel pelo projeto que gere ou copie o executavel.
    echo.
    pause
    exit /b 1
)

start "" "%~dp0AtualizarPlanilhas.exe"
