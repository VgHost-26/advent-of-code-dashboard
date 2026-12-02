# Universal native Windows PowerShell wrapper. Canonical logic: scripts\aoc.py.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"

if (Test-Path $VenvPython) {
    $Python = $VenvPython
    $PythonArgs = @()
} else {
    $Python = (Get-Command python -ErrorAction SilentlyContinue).Source
    $PythonArgs = @()
    if (-not $Python) { $Python = (Get-Command python3 -ErrorAction SilentlyContinue).Source }
    if (-not $Python) {
        $Python = (Get-Command py -ErrorAction SilentlyContinue).Source
        $PythonArgs = @("-3")
    }
    if (-not $Python) { throw "Python not found; install Python 3.10+" }

    Write-Host "[aoc] virtualenv not found - creating .venv ..."
    & $Python @PythonArgs -m venv (Join-Path $Root ".venv")
    if (Test-Path $VenvPython) {
        $Python = $VenvPython
        $PythonArgs = @()
    }
    & $Python @PythonArgs -m pip --version *> $null
    if ($LASTEXITCODE -ne 0) { & $Python @PythonArgs -m ensurepip --upgrade *> $null }
    & $Python @PythonArgs -c "import requests" *> $null
    if ($LASTEXITCODE -ne 0) {
        & $Python @PythonArgs -m pip install -r (Join-Path $Root "requirements.txt")
    }
}

if (Test-Path $VenvPython) {
    & $VenvPython -c "import requests" *> $null
    if ($LASTEXITCODE -ne 0) {
        & $VenvPython -m pip install -r (Join-Path $Root "requirements.txt")
    }
    $Python = $VenvPython
    $PythonArgs = @()
}

& $Python @PythonArgs (Join-Path $Root "scripts\aoc.py") @args
exit $LASTEXITCODE
