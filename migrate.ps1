$ErrorActionPreference = "Stop"

$envPath = Join-Path $PSScriptRoot ".env"
if (-not (Test-Path $envPath)) {
    Write-Host "Missing .env file." -ForegroundColor Red
    Write-Host "Copy .env.example to .env and update DATABASE_URL before running migration."
    Write-Host "Example: copy .env.example .env"
    exit 1
}

Write-Host "Running Alembic migration..."

$pythonPath = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonPath)) {
    $pythonPath = "python"
}

& $pythonPath -m alembic upgrade head

