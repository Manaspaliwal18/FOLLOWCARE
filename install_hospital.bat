@echo off
setlocal
title FollowCare - One-Time Installation
cd /d "%~dp0"

echo FollowCare - Alokik Hospital one-time installation
echo This installs dependencies and builds the offline web interface.
echo.

python --version >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Python 3.11 or newer is required and must be on PATH.
  pause
  exit /b 1
)
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 (
  echo [ERROR] Python 3.11 or newer is required.
  pause
  exit /b 1
)
node --version >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Node.js LTS is required for this one-time build.
  pause
  exit /b 1
)
npm --version >nul 2>&1
if errorlevel 1 (
  echo [ERROR] npm is required. Reinstall Node.js LTS with npm enabled.
  pause
  exit /b 1
)

echo [1/4] Installing Python packages...
python -m pip install -r backend\requirements.txt
if errorlevel 1 goto failed

echo [2/4] Installing locked frontend packages...
pushd frontend
call npm ci
if errorlevel 1 (
  popd
  goto failed
)

echo [3/4] Building offline web interface...
call npm run build
if errorlevel 1 (
  popd
  goto failed
)
popd

echo [4/5] Preparing local data folders...
if not exist "backups" mkdir backups
if not exist "frontend\dist\index.html" goto failed

echo [5/5] Creating a FollowCare desktop shortcut...
powershell -NoProfile -Command "$shell = New-Object -ComObject WScript.Shell; $shortcut = $shell.CreateShortcut([IO.Path]::Combine([Environment]::GetFolderPath('Desktop'), 'FollowCare - Alokik Hospital.lnk')); $shortcut.TargetPath = (Join-Path '%CD%' 'run_hospital.bat'); $shortcut.WorkingDirectory = '%CD%'; $shortcut.Description = 'FollowCare - Alokik Hospital'; $shortcut.Save()"
if errorlevel 1 echo [WARNING] Desktop shortcut could not be created. Use run_hospital.bat directly.

echo.
echo Installation complete. Start FollowCare with run_hospital.bat.
echo Patient data will be stored in followcare.db in this folder.
echo First-run temporary credentials are printed in the server console.
pause
exit /b 0

:failed
echo.
echo [ERROR] Installation did not complete. Check the error above and DEPLOYMENT.md.
pause
exit /b 1
