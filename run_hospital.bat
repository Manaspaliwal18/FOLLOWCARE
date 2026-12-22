@echo off
setlocal enabledelayedexpansion

title FollowCare - Alokik Hospital Follow-Up Automation Platform

echo =====================================================================
echo           FOLLOWCARE - ALOKIK HOSPITAL EDITION (OFFLINE)
echo =====================================================================
echo.
echo [1/3] Setting up environment...
cd /d "%~dp0"
set PYTHONPATH=%CD%\backend;%PYTHONPATH%
set HOSPITAL_NAME=Alokik Hospital
set HOSPITAL_TIMEZONE=Asia/Kolkata
set OFFLINE_MODE=true
set BACKUP_DIR=%CD%\backups

if not exist "backups" (
    mkdir backups
)

echo [2/3] Checking Python installation...
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python 3.11+ is not found in your system PATH!
    echo Please install Python 3.11 from python.org and re-run.
    pause
    exit /b 1
)
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 (
    echo [ERROR] Python 3.11 or newer is required.
    pause
    exit /b 1
)

if not exist "frontend\dist\index.html" (
    echo [ERROR] The offline interface is not built yet.
    echo Run install_hospital.bat once, then start FollowCare again.
    pause
    exit /b 1
)

echo [3/3] Launching FollowCare unified service on port 8000...
echo Hospital Portal will be accessible at: http://localhost:8000
echo.
echo Press Ctrl+C in this console window to stop the server.
echo.

start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 3; Start-Process 'http://localhost:8000'"

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend
pause
