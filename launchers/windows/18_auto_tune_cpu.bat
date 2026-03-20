@echo off
chcp 65001 >nul
setlocal
set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%..\.."
cd /d "%PROJECT_ROOT%"
title Auto Tune CPU (smoke FEMNIST)
echo [START] Auto Tune CPU (smoke FEMNIST)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PROJECT_ROOT%\scripts\win_entry.ps1" -Action auto_tune_cpu -Manifest "tuning/auto_tune_smoke_femnist.yaml" -EnvName dtgblockfl
echo.
pause
endlocal
