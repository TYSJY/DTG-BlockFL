@echo off
chcp 65001 >nul
setlocal
set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%..\.."
cd /d "%PROJECT_ROOT%"
title Auto Tune GPU (MNIST quick)
echo [START] Auto Tune GPU (MNIST quick)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PROJECT_ROOT%\scripts\win_entry.ps1" -Action auto_tune_gpu -Manifest "tuning/auto_tune_mnist_quick.yaml" -EnvName dtgblockfl_gpu
echo.
pause
endlocal
