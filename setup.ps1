# VidBrief - Automated PowerShell Setup
$ErrorActionPreference = "Stop"

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "              VidBrief - Automated Setup" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Check Python
Write-Host "[1/5] Checking Python..." -ForegroundColor Yellow
$py = Get-Command py -ErrorAction SilentlyContinue
$python = Get-Command python -ErrorAction SilentlyContinue

if ($py) {
    $pyCmd = "py -3"
} elseif ($python) {
    $pyCmd = "python"
} else {
    Write-Error "Python 3 is not found! Please install Python 3.11 or 3.12 from https://www.python.org/"
    exit 1
}
Write-Host "  Found Python: $pyCmd" -ForegroundColor Green

# 2. Check Node & npm
Write-Host "[2/5] Checking Node.js and npm..." -ForegroundColor Yellow
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Error "Node.js is not found! Please install Node 18+ from https://nodejs.org/"
    exit 1
}
$npmCmd = if (Get-Command npm.cmd -ErrorAction SilentlyContinue) { "npm.cmd" } else { "npm" }
Write-Host "  Found Node & npm." -ForegroundColor Green

# 3. Setup Virtual Environment
Write-Host "[3/5] Setting up Python virtual environment..." -ForegroundColor Yellow
if (-not (Test-Path ".venv")) {
    Write-Host "  Creating .venv..."
    & $pyCmd.Split(' ')[0] -m venv .venv
}
Write-Host "  Installing backend dependencies..."
& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt"

# 4. Frontend Dependencies
Write-Host "[4/5] Installing frontend dependencies..." -ForegroundColor Yellow
Push-Location frontend
& $npmCmd install
Pop-Location

# 5. Storage and Environment
Write-Host "[5/5] Ensuring storage directories and environment config..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "storage\uploads", "storage\outputs", "storage\temp" | Out-Null

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "  Created .env from .env.example. Please configure your API keys." -ForegroundColor Magenta
} else {
    Write-Host "  .env already exists." -ForegroundColor Gray
}

Write-Host ""
Write-Host "========================================================" -ForegroundColor Green
Write-Host "        VidBrief Setup Completed Successfully!" -ForegroundColor Green
Write-Host "========================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:"
Write-Host "  1. Edit .env with your LLM API key (OPENAI_API_KEY or GOOGLE_API_KEY)."
Write-Host "  2. Run '.\start.ps1' or 'start.bat' to launch the app."
Write-Host ""
