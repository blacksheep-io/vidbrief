@echo off
setlocal enabledelayedexpansion

echo ========================================================
echo               VidBrief - Automated Setup
echo ========================================================
echo.

:: 1. Check Python
echo [1/5] Checking Python installation...
py -3 --version >nul 2>&1
if %errorlevel% equ 0 (
    set PY_CMD=py -3
    goto :PYTHON_OK
)
python --version >nul 2>&1
if %errorlevel% equ 0 (
    set PY_CMD=python
    goto :PYTHON_OK
)
echo [ERROR] Python 3 is not found! Please install Python 3.11 or 3.12 from https://www.python.org/
pause
exit /b 1

:PYTHON_OK
echo   Found Python: !PY_CMD!

:: 2. Check Node & npm
echo [2/5] Checking Node.js and npm...
call node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js is not found! Please install Node.js 18+ from https://nodejs.org/
    pause
    exit /b 1
)
call npm.cmd --version >nul 2>&1
if %errorlevel% equ 0 (
    set NPM_CMD=npm.cmd
) else (
    set NPM_CMD=npm
)
echo   Found Node & npm.

:: 3. Python Virtual Environment
echo [3/5] Setting up Python virtual environment...
if not exist ".venv" (
    echo   Creating .venv...
    !PY_CMD! -m venv .venv
)
echo   Installing backend dependencies...
call .\.venv\Scripts\python.exe -m pip install --upgrade pip
call .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

:: 4. Frontend Dependencies
echo [4/5] Installing frontend dependencies...
cd frontend
call !NPM_CMD! install
cd ..

:: 5. Storage and Environment
echo [5/5] Initializing storage directories and .env...
if not exist "storage\uploads" mkdir storage\uploads
if not exist "storage\outputs" mkdir storage\outputs
if not exist "storage\temp" mkdir storage\temp

if not exist ".env" (
    echo   Creating .env from .env.example...
    copy .env.example .env >nul
    echo   NOTE: Please edit .env and configure your OPENAI_API_KEY or GOOGLE_API_KEY.
) else (
    echo   .env already exists.
)

echo.
echo ========================================================
echo         VidBrief Setup Completed Successfully!
echo ========================================================
echo.
echo Next steps:
echo   1. Edit .env with your LLM API key (e.g. OPENAI_API_KEY or GOOGLE_API_KEY).
echo   2. Run 'start.bat' to start the backend, worker, and frontend.
echo.
pause
