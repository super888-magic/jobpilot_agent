$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$BackendRoot = Join-Path $ProjectRoot "backend"
Set-Location $BackendRoot

if (Test-Path (Join-Path $ProjectRoot ".env")) {
    Get-Content (Join-Path $ProjectRoot ".env") | ForEach-Object {
        if ($_ -match '^([^#][^=]+)=(.*)$') {
            [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], "Process")
        }
    }
}

$PythonExe = $env:JOBPILOT_PYTHON_EXE
if (-not $PythonExe -or -not (Test-Path $PythonExe)) {
    $Command = Get-Command python -ErrorAction SilentlyContinue
    if ($Command) {
        $PythonExe = $Command.Source
    }
}
if (-not $PythonExe -or -not (Test-Path $PythonExe)) {
    throw "Python executable not found. Set JOBPILOT_PYTHON_EXE or reinstall the backend scheduled task from an Administrator PowerShell where python works."
}

& $PythonExe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
