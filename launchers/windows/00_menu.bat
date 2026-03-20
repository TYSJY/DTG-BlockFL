@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
title DTG-BlockFL Windows Launcher (organized)

:main
cls
echo ============================================================
echo DTG-BlockFL Windows Launcher - organized
echo ============================================================
echo [1] Environment and doctor
echo [2] Quick tests
echo [3] Trend experiments
echo [4] Paper experiments
echo [5] Result tools
echo [6] Auto tuning
echo [Q] Exit
echo.
choice /c 123456Q /n /m "Select: "
if errorlevel 7 goto end
if errorlevel 6 goto autotune
if errorlevel 5 goto tools
if errorlevel 4 goto paper
if errorlevel 3 goto trend
if errorlevel 2 goto quick
if errorlevel 1 goto env
goto main

:env
cls
echo ---------------- Environment and doctor ----------------
echo [1] Create or repair CPU env  (dtgblockfl)
echo [2] Create or repair GPU env  (dtgblockfl_gpu)
echo [3] CPU doctor
echo [4] GPU doctor
echo [5] Validate project structure
echo [B] Back
echo.
choice /c 12345B /n /m "Select: "
if errorlevel 6 goto main
if errorlevel 5 call "17_validate_project.bat" & goto env
if errorlevel 4 call "03_gpu_doctor.bat" & goto env
if errorlevel 3 call "04_cpu_doctor.bat" & goto env
if errorlevel 2 call "02_create_gpu_env.bat" & goto env
if errorlevel 1 call "01_create_cpu_env.bat" & goto env
goto env

:quick
cls
echo ---------------- Quick tests ----------------
echo [1] Smoke test CPU
echo [2] Very short MNIST quick test CPU
echo [3] Very short MNIST quick test GPU
echo [B] Back
echo.
choice /c 123B /n /m "Select: "
if errorlevel 4 goto main
if errorlevel 3 call "07_mnist_quick_gpu.bat" & goto quick
if errorlevel 2 call "06_mnist_quick_cpu.bat" & goto quick
if errorlevel 1 call "05_smoke_cpu.bat" & goto quick
goto quick

:trend
cls
echo ---------------- Trend experiments ----------------
echo [1] Baseline trend CPU
echo [2] Baseline trend GPU
echo [3] Attack trend CPU
echo [4] Attack trend GPU
echo [5] CIFAR trend CPU
echo [6] CIFAR trend GPU
echo [B] Back
echo.
choice /c 123456B /n /m "Select: "
if errorlevel 7 goto main
if errorlevel 6 call "13_cifar_trend_gpu.bat" & goto trend
if errorlevel 5 call "12_cifar_trend_cpu.bat" & goto trend
if errorlevel 4 call "11_attack_trend_gpu.bat" & goto trend
if errorlevel 3 call "10_attack_trend_cpu.bat" & goto trend
if errorlevel 2 call "09_baseline_trend_gpu.bat" & goto trend
if errorlevel 1 call "08_baseline_trend_cpu.bat" & goto trend
goto trend

:paper
cls
echo ---------------- Paper experiments ----------------
echo [1] Main method table CPU
echo [2] Main method table GPU
echo [3] Baseline main table CPU
echo [4] Baseline main table GPU
echo [5] Strict backdoor table CPU
echo [6] Strict backdoor table GPU
echo [7] Ablation table CPU
echo [8] Ablation table GPU
echo [9] Accountability table CPU
echo [A] Accountability table GPU
echo [F] Full paper reproduction CPU
echo [G] Full paper reproduction GPU
echo [B] Back
echo.
choice /c 123456789AFGB /n /m "Select: "
if errorlevel 13 goto main
if errorlevel 12 call "32_paper_full_gpu.bat" & goto paper
if errorlevel 11 call "31_paper_full_cpu.bat" & goto paper
if errorlevel 10 call "30_paper_accountability_gpu.bat" & goto paper
if errorlevel 9 call "29_paper_accountability_cpu.bat" & goto paper
if errorlevel 8 call "28_paper_ablation_gpu.bat" & goto paper
if errorlevel 7 call "27_paper_ablation_cpu.bat" & goto paper
if errorlevel 6 call "26_paper_strict_backdoor_gpu.bat" & goto paper
if errorlevel 5 call "25_paper_strict_backdoor_cpu.bat" & goto paper
if errorlevel 4 call "24_paper_baselines_gpu.bat" & goto paper
if errorlevel 3 call "23_paper_baselines_cpu.bat" & goto paper
if errorlevel 2 call "22_paper_main_gpu.bat" & goto paper
if errorlevel 1 call "21_paper_main_cpu.bat" & goto paper
goto paper


:autotune
cls
echo ---------------- Auto tuning ----------------
echo [1] Auto tune smoke spec CPU

echo [2] Auto tune smoke spec GPU

echo [3] Auto tune MNIST quick CPU

echo [4] Auto tune MNIST quick GPU

echo [5] Auto tune custom spec CPU

echo [6] Auto tune custom spec GPU

echo [7] Open tuning outputs folder

echo [B] Back
echo.
choice /c 1234567B /n /m "Select: "
if errorlevel 8 goto main
if errorlevel 7 goto autotune_open
if errorlevel 6 goto autotune_custom_gpu
if errorlevel 5 goto autotune_custom_cpu
if errorlevel 4 call "20_auto_tune_mnist_quick_gpu.bat" & goto autotune
if errorlevel 3 call "20_auto_tune_mnist_quick_cpu.bat" & goto autotune
if errorlevel 2 call "19_auto_tune_gpu.bat" & goto autotune
if errorlevel 1 call "18_auto_tune_cpu.bat" & goto autotune
goto autotune

:autotune_custom_cpu
cls
echo ---------------- Auto tuning / custom spec CPU ----------------
echo Enter a spec path relative to project root.
echo Example: tuning/auto_tune_mnist_quick.yaml
echo Leave empty to cancel.
echo.
set "AUTO_SPEC="
set /p AUTO_SPEC=Spec path: 
if not defined AUTO_SPEC goto autotune
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\scripts\win_entry.ps1" -Action auto_tune_cpu -Manifest "%AUTO_SPEC%" -EnvName dtgblockfl
goto autotune

:autotune_custom_gpu
cls
echo ---------------- Auto tuning / custom spec GPU ----------------
echo Enter a spec path relative to project root.
echo Example: tuning/auto_tune_mnist_quick.yaml
echo Leave empty to cancel.
echo.
set "AUTO_SPEC="
set /p AUTO_SPEC=Spec path: 
if not defined AUTO_SPEC goto autotune
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\scripts\win_entry.ps1" -Action auto_tune_gpu -Manifest "%AUTO_SPEC%" -EnvName dtgblockfl_gpu
goto autotune

:autotune_open
set "TUNING_DIR=%~dp0..\..\outputs\tuning"
if not exist "%TUNING_DIR%" mkdir "%TUNING_DIR%"
start "" explorer.exe "%TUNING_DIR%"
goto autotune

:tools
cls
echo ---------------- Result tools ----------------
echo [1] Summarize CSV and registry
echo [2] Plot from latest metrics
echo [3] Open outputs folder
echo [4] Validate project structure
echo [B] Back
echo.
choice /c 1234B /n /m "Select: "
if errorlevel 5 goto main
if errorlevel 4 call "17_validate_project.bat" & goto tools
if errorlevel 3 call "16_open_outputs.bat" & goto tools
if errorlevel 2 call "15_plot_latest.bat" & goto tools
if errorlevel 1 call "14_summarize_results.bat" & goto tools
goto tools

:end
endlocal
