@echo off

chcp 65001 >nul

setlocal

set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%..\.."
cd /d "%PROJECT_ROOT%"

title Trend Baselines GPU
echo [START] Trend Baselines GPU
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PROJECT_ROOT%\scripts\win_entry.ps1" -Action trend_baseline_gpu -EnvName dtgblockfl_gpu
echo.
pause
endlocal
