@echo off
setlocal enabledelayedexpansion

echo ========================================================
echo               VidBrief - Launch Application
echo ========================================================
echo.

:: Check .env
if not exist ".env" (
    echo [WARNING] .env not found! Copying from .env.example...
    copy .env.example .env >nul
    echo Please configure your API keys in .env.
)

:: Check Docker for Redis / Postgres (optional)
docker --version >nul 2>&1
if %errorlevel% equ 0 (
    echo [Docker] Docker is available. Starting infrastructure (Postgres + Redis)...
    docker compose up -d
) else (
    echo [Info] Docker not detected. VidBrief will run with local SQLite database.
)

echo.
echo [1/3] Starting FastAPI Backend on http://localhost:8000 ...
start "VidBrief Backend (API)" cmd /k "cd /d %~dp0backend && ..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

echo [2/3] Starting Redis Worker ...
start "VidBrief Worker" cmd /k "cd /d %~dp0backend && ..\.venv\Scripts\python.exe -m app.workers.worker"

echo [3/3] Starting React Frontend on http://localhost:5173 ...
call npm.cmd --version >nul 2>&1
if %errorlevel% equ 0 (
    set NPM_CMD=npm.cmd
) else (
    set NPM_CMD=npm
)
start "VidBrief Frontend" cmd /k "cd /d %~dp0frontend && !NPM_CMD! run dev"

echo.
echo ========================================================
echo            VidBrief Services Are Running!
echo ========================================================
echo.
echo   - Web UI:       http://localhost:5173
echo   - Backend API:  http://localhost:8000
echo   - API Docs:     http://localhost:8000/docs
echo.
echo To shut down all services, run 'stop.bat'.
echo.
