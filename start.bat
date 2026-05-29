@echo off
chcp 65001 >nul
title APFlow — Windows Demo Launcher
echo ============================================
echo   APFlow — AI-native AP Automation
echo   Windows Demo Launcher
echo ============================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not on PATH.
    echo Please install Python 3.11+ from https://python.org
    pause
    exit /b 1
)

REM Check Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not on PATH.
    echo Please install Node.js 18+ from https://nodejs.org
    pause
    exit /b 1
)

echo [1/4] Setting up Python virtual environment...
if not exist backend\venv (
    python -m venv backend\venv
)

echo [2/4] Installing backend dependencies...
call backend\venv\Scripts\pip install -q -r backend\requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install backend dependencies.
    pause
    exit /b 1
)

echo [3/4] Installing frontend dependencies...
cd frontend
if not exist node_modules (
    call npm install
    if errorlevel 1 (
        echo [ERROR] Failed to install frontend dependencies.
        pause
        exit /b 1
    )
)
cd ..

echo [4/4] Starting APFlow services...
echo.
echo Backend will run on:  http://localhost:8000
echo Frontend will run on: http://localhost:3001
echo.
echo Press any key to launch both services in separate windows...
pause >nul

REM Start backend in new window
echo Starting backend...
start "APFlow Backend" cmd /k "cd /d %~dp0backend && ..\venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

REM Wait a moment for backend to initialize
timeout /t 3 /nobreak >nul

REM Start frontend in new window (port 3001 to avoid conflict with 1INAI portal)
echo Starting frontend...
start "APFlow Frontend" cmd /k "cd /d %~dp0frontend && set PORT=3001 && npm start"

echo.
echo ============================================
echo Both services launching in separate windows.
echo.
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:3001
echo API Docs: http://localhost:8000/docs
echo.
echo Close the command windows to stop the services.
echo ============================================
timeout /t 5
