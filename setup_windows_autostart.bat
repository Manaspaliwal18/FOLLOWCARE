@echo off
setlocal enabledelayedexpansion

echo =====================================================================
echo    FOLLOWCARE - WINDOWS AUTOSTART CONFIGURATION (ALOKIK HOSPITAL)
echo =====================================================================
echo.

set SCRIPT_DIR=%~dp0
set TARGET_BAT=%SCRIPT_DIR%run_hospital.bat
set STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
set SHORTCUT_PATH=%STARTUP_DIR%\FollowCare_AlokikHospital.lnk

echo Configuring autostart shortcut...
echo Source target:   %TARGET_BAT%
echo Startup folder:  %STARTUP_DIR%
echo.

powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%SHORTCUT_PATH%'); $s.TargetPath = '%TARGET_BAT%'; $s.WorkingDirectory = '%SCRIPT_DIR%'; $s.WindowStyle = 1; $s.Description = 'FollowCare - Alokik Hospital Follow-Up Automation'; $s.Save()"

if %ERRORLEVEL% equ 0 (
    echo [SUCCESS] FollowCare has been configured to launch automatically on Windows boot!
    echo Shortcut created at: %SHORTCUT_PATH%
) else (
    echo [ERROR] Failed to create startup shortcut.
)

echo.
pause
