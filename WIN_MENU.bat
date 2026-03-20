\
@echo off
chcp 65001 >nul
setlocal
set "LAUNCHER_DIR=%~dp0launchers\windows"
if not exist "%LAUNCHER_DIR%\00_menu.bat" (
    echo [ERROR] Cannot find launchers\windows\00_menu.bat
    pause
    exit /b 1
)
cd /d "%LAUNCHER_DIR%"
call "00_menu.bat"
endlocal
