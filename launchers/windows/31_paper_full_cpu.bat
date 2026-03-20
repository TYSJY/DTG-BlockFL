@echo off

chcp 65001 >nul

setlocal

set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%..\.."
cd /d "%PROJECT_ROOT%"

title Paper Full Reproduction CPU
echo [START] Paper Full Reproduction CPU
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PROJECT_ROOT%\scripts\win_entry.ps1" -Action paper_full_cpu -EnvName dtgblockfl
echo.
pause
endlocal
