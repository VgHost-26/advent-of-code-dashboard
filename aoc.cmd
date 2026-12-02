@echo off
setlocal
rem Universal native Windows CMD wrapper. Canonical logic: scripts\aoc.py.
set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

set "PY="
set "PY_ARGS="
set "VENV_PY=%ROOT%\.venv\Scripts\python.exe"

if exist "%VENV_PY%" set "PY=%VENV_PY%"

if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  where python3 >nul 2>nul && set "PY=python3"
)
if not defined PY (
  where py >nul 2>nul && set "PY=py" && set "PY_ARGS=-3"
)
if not defined PY (
  echo [aoc] Python not found; install Python 3.10+ 1>&2
  exit /b 1
)

if not exist "%VENV_PY%" (
  echo [aoc] virtualenv not found - creating .venv ...
  %PY% %PY_ARGS% -m venv "%ROOT%\.venv" 1>nul 2>nul
  if exist "%VENV_PY%" (
    set "PY=%VENV_PY%"
    set "PY_ARGS="
  )
  %PY% %PY_ARGS% -m pip --version >nul 2>nul || %PY% %PY_ARGS% -m ensurepip --upgrade >nul 2>nul
  %PY% %PY_ARGS% -c "import requests" >nul 2>nul || %PY% %PY_ARGS% -m pip install -r "%ROOT%\requirements.txt"
)

if exist "%VENV_PY%" (
  %VENV_PY% -c "import requests" >nul 2>nul || %VENV_PY% -m pip install -r "%ROOT%\requirements.txt"
)

%PY% %PY_ARGS% "%ROOT%\scripts\aoc.py" %*
exit /b %ERRORLEVEL%
