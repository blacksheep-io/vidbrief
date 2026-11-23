# VidBrief - Stop Application (PowerShell)
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "              VidBrief - Stopping Services" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""

# Stop processes
Get-Process | Where-Object { $_.MainWindowTitle -like "*VidBrief*" } | Stop-Process -Force -ErrorAction SilentlyContinue

if (Get-Command docker -ErrorAction SilentlyContinue) {
    Write-Host "Stopping Docker services..." -ForegroundColor Yellow
    docker compose stop
}

Write-Host "All VidBrief processes have been stopped." -ForegroundColor Green
