$ErrorActionPreference = "Stop"

# Run Django locally over HTTP on port 8010, without changing production settings.
Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Host "Backend virtual environment not found." -ForegroundColor Red
    Write-Host "Create it first with: py -m venv venv" -ForegroundColor Yellow
    Write-Host "Then install dependencies with: .\venv\Scripts\python.exe -m pip install -r requirements.txt" -ForegroundColor Yellow
    exit 1
}

$env:DJANGO_DEBUG = "true"
$env:DJANGO_SECURE_SSL_REDIRECT = "false"

Write-Host "Starting WorkGuard AI backend at http://127.0.0.1:8010/" -ForegroundColor Green
& $python manage.py runserver 127.0.0.1:8010
