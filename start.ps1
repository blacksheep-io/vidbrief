# VidBrief - Launch Application (PowerShell)
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "              VidBrief - Launch Application" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Copied .env from .env.example. Please configure API keys." -ForegroundColor Yellow
}

# Optional Docker
if (Get-Command docker -ErrorAction SilentlyContinue) {
    Write-Host "[Docker] Starting Docker infrastructure (Postgres + Redis)..." -ForegroundColor Yellow
    docker compose up -d
} else {
    Write-Host "[Info] Docker not found. VidBrief is configured for zero-config SQLite mode." -ForegroundColor Gray
}

# 1. Start Backend
Write-Host "[1/3] Starting Backend API on http://localhost:8000 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$ScriptDir\backend'; & '..\.venv\Scripts\python.exe' -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

# 2. Start Worker
Write-Host "[2/3] Starting Background Worker ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$ScriptDir\backend'; & '..\.venv\Scripts\python.exe' -m app.workers.worker"

# 3. Start Frontend
$npmCmd = if (Get-Command npm.cmd -ErrorAction SilentlyContinue) { "npm.cmd" } else { "npm" }
Write-Host "[3/3] Starting React Frontend on http://localhost:5173 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$ScriptDir\frontend'; & $npmCmd run dev"

Write-Host ""
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "           VidBrief Services Are Running!" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  - Web UI:       http://localhost:5173" -ForegroundColor Green
Write-Host "  - Backend API:  http://localhost:8000" -ForegroundColor Green
Write-Host "  - API Docs:     http://localhost:8000/docs" -ForegroundColor Green
Write-Host ""
Write-Host "Run '.\stop.ps1' or 'stop.bat' to stop all services."
