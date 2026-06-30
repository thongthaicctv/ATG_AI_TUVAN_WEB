$ErrorActionPreference = "Stop"

Write-Host "Starting ATG AI TUVAN WEB..."

$pythonPath = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonPath)) {
    $pythonPath = "python"
}

& $pythonPath -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
