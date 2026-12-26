@echo off
rem Acha o Python no Windows, mesmo se este programa foi aberto antes de ele ser instalado.
setlocal
for %%p in (python.exe py.exe) do call :tenta "%%p" && goto achou
for /f "delims=" %%d in ('dir /b /ad /o-n "%LOCALAPPDATA%\Programs\Python\Python3*" 2^>nul') do call :tenta "%LOCALAPPDATA%\Programs\Python\%%d\python.exe" && goto achou
for /f "delims=" %%d in ('dir /b /ad /o-n "%ProgramFiles%\Python3*" 2^>nul') do call :tenta "%ProgramFiles%\%%d\python.exe" && goto achou
if "%~2"=="abrir" echo ATENCAO: falta o Python 3.12 ou mais novo nesta maquina. A memoria automatica e a trava estao DESLIGADAS. Conte ao dono e siga sistema/fluxos/instalar.md antes de qualquer outra coisa.
exit /b 0

:achou
"%PY%" "%~dp0%~1" %2 %3 %4 %5
exit /b %errorlevel%

:tenta
"%~1" -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>&1 <nul || exit /b 1
set "PY=%~1"
exit /b 0
