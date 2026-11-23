@echo off
setlocal

echo ========================================================
echo               VidBrief - Stopping Services
echo ========================================================
echo.

echo Terminating running VidBrief processes...

:: Stop Uvicorn / Python processes started by VidBrief
taskkill /F /FI "WINDOWTITLE eq VidBrief Backend*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq VidBrief Worker*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq VidBrief Frontend*" >nul 2>&1

:: Stop docker containers if running
docker --version >nul 2>&1
if %errorlevel% equ 0 (
    echo Stopping Docker services...
    docker compose stop >nul 2>&1
)

echo.
echo All VidBrief services have been stopped.
echo.
pause
