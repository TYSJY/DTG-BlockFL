param(
    [Parameter(Mandatory = $true)][string]$Action,
    [string]$Manifest = "",
    [string]$EnvName = ""
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"

# Optional preferred conda home. Leave empty to use auto-detection,
# or set environment variable DTG_CONDA_HOME before launching.
$PreferredCondaHome = ""

function Resolve-CondaHome {
    $candidates = @()

    if ($PreferredCondaHome) {
        $candidates += $PreferredCondaHome
    }

    if ($env:DTG_CONDA_HOME) {
        $candidates += $env:DTG_CONDA_HOME
    }

    if ($env:CONDA_EXE) {
        $p = Split-Path -Parent $env:CONDA_EXE
        if ((Split-Path -Leaf $p) -ieq "Scripts") {
            $candidates += (Split-Path -Parent $p)
        } else {
            $candidates += $p
        }
    }

    if ($env:CONDA_BAT) {
        $p = Split-Path -Parent $env:CONDA_BAT
        if ((Split-Path -Leaf $p) -ieq "condabin") {
            $candidates += (Split-Path -Parent $p)
        } else {
            $candidates += $p
        }
    }

    $userHome = [Environment]::GetFolderPath("UserProfile")
    if ($userHome) {
        foreach ($name in @("anaconda3", "miniconda3", "mambaforge", "miniforge3")) {
            $candidates += (Join-Path $userHome $name)
        }
    }

    $candidates += @(
        "C:\ProgramData\anaconda3",
        "C:\ProgramData\miniconda3",
        "C:\tools\miniconda3"
    )

    foreach ($base in $candidates | Where-Object { $_ } | Select-Object -Unique) {
        $condaExe = Join-Path $base "Scripts\conda.exe"
        if (Test-Path $condaExe) {
            return $base
        }
    }

    throw "Cannot find Anaconda/Miniconda. Set DTG_CONDA_HOME or install Conda in a standard location."
}

function Get-CondaExe {
    return (Join-Path (Resolve-CondaHome) "Scripts\conda.exe")
}

function Resolve-EnvName {
    param(
        [string]$PreferredName,
        [string]$Role
    )

    if (-not [string]::IsNullOrWhiteSpace($PreferredName)) {
        return $PreferredName
    }

    if ($Role -eq "gpu") {
        return "dtgblockfl_gpu"
    }

    return "dtgblockfl"
}

function Get-EnvPython {
    param([string]$TargetEnv)

    $condaHome = Resolve-CondaHome
    $py = Join-Path $condaHome ("envs\" + $TargetEnv + "\python.exe")

    if (-not (Test-Path $py)) {
        throw "Python not found for conda env: $TargetEnv`nExpected: $py"
    }

    return $py
}

function Test-EnvExists {
    param([string]$TargetEnv)

    try {
        $py = Get-EnvPython -TargetEnv $TargetEnv
        return (Test-Path $py)
    } catch {
        return $false
    }
}

function Ensure-Env {
    param([string]$TargetEnv)

    if (-not (Test-EnvExists -TargetEnv $TargetEnv)) {
        throw "Conda env not found: $TargetEnv"
    }
}

function Run-InEnv {
    param(
        [string]$Role,
        [string[]]$PyArgs
    )

    $resolved = Resolve-EnvName -PreferredName $EnvName -Role $Role
    Ensure-Env -TargetEnv $resolved
    $py = Get-EnvPython -TargetEnv $resolved

    Write-Host ("[INFO] using env: {0}" -f $resolved) -ForegroundColor Cyan
    & $py @PyArgs

    if ($LASTEXITCODE -ne 0) {
        Write-Host ("[ERROR] command failed with exit code {0}" -f $LASTEXITCODE) -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

function Install-Env {
    param(
        [string]$TargetEnv,
        [string]$TorchRequirementFile
    )

    $condaExe = Get-CondaExe

    if (-not (Test-EnvExists -TargetEnv $TargetEnv)) {
        Write-Host ("[1/5] creating env {0} ..." -f $TargetEnv) -ForegroundColor Cyan
        & $condaExe create -n $TargetEnv python=3.10 -y
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } else {
        Write-Host ("[1/5] env exists, repairing {0} ..." -f $TargetEnv) -ForegroundColor Yellow
    }

    $py = Get-EnvPython -TargetEnv $TargetEnv

    Write-Host "[2/5] upgrading pip ..." -ForegroundColor Cyan
    & $py -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "[3/5] installing torch dependencies ..." -ForegroundColor Cyan
    & $py -m pip install -r $TorchRequirementFile
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "[4/6] installing project requirements ..." -ForegroundColor Cyan
    & $py -m pip install --upgrade --force-reinstall -r "requirements.txt"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "[5/6] repairing NumPy / SciPy / scikit-learn compatibility ..." -ForegroundColor Cyan
    & $py -m pip install --upgrade --force-reinstall --no-cache-dir numpy==1.26.4 scipy==1.12.0 scikit-learn==1.4.1.post1 pandas==2.2.1 matplotlib==3.8.3
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "[6/7] installing helper packages ..." -ForegroundColor Cyan
    & $py -m pip install jupyter ipykernel
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "[7/7] final compatibility lock (keep NumPy < 2) ..." -ForegroundColor Cyan
    & $py -m pip uninstall -y opencv-python opencv-python-headless | Out-Null
    & $py -m pip install --upgrade --force-reinstall --no-cache-dir numpy==1.26.4 scipy==1.12.0 scikit-learn==1.4.1.post1 pandas==2.2.1 matplotlib==3.8.3
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host ("[DONE] env ready: {0}" -f $TargetEnv) -ForegroundColor Green
}

function Run-Manifest {
    param(
        [string]$Role,
        [string]$ManifestPath
    )

    if ([string]::IsNullOrWhiteSpace($ManifestPath)) {
        throw "Manifest path is empty."
    }

    if ($Role -eq "gpu") {
        $env:DTG_FORCE_DEVICE = "cuda"
    } elseif ($Role -eq "cpu") {
        $env:DTG_FORCE_DEVICE = "cpu"
    }

    try {
        Run-InEnv -Role $Role -PyArgs @(
            "scripts/launch_experiments.py",
            "--manifest", $ManifestPath,
            "--max_workers", "1"
        )
    } finally {
        Remove-Item Env:DTG_FORCE_DEVICE -ErrorAction SilentlyContinue
    }
}

function Plot-Latest {
    $metricDir = Join-Path $ProjectRoot "outputs\metrics"
    if (-not (Test-Path $metricDir)) {
        Write-Host "[WARN] outputs\metrics does not exist yet." -ForegroundColor Yellow
        return
    }

    $latest = Get-ChildItem -Path $metricDir -Filter *.jsonl -File |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1

    if (-not $latest) {
        Write-Host "[WARN] no metrics jsonl file found." -ForegroundColor Yellow
        return
    }

    $outDir = Join-Path $ProjectRoot "outputs\figures\latest_run"
    Run-InEnv -Role "cpu" -PyArgs @(
        "scripts/plot_metrics.py",
        "--input", $latest.FullName,
        "--outdir", $outDir
    )

    Write-Host ("[DONE] figure written from latest metrics: {0}" -f $latest.Name) -ForegroundColor Green
}

switch ($Action) {
    "create_cpu_env" { Install-Env -TargetEnv "dtgblockfl" -TorchRequirementFile "requirements-cpu-pytorch.txt" }
    "create_cuda_env" { Install-Env -TargetEnv "dtgblockfl_gpu" -TorchRequirementFile "requirements-cu118-pytorch.txt" }

    "doctor" { Run-InEnv -Role "cpu" -PyArgs @("scripts/doctor.py") }
    "gpu_doctor" { Run-InEnv -Role "gpu" -PyArgs @("scripts/doctor.py", "--expect_cuda") }

    "smoke_cpu" {
        Run-InEnv -Role "cpu" -PyArgs @(
            "run.py",
            "--config", "configs/smoke_femnist_dtg.yaml",
            "--set", "device=cpu"
        )
    }

    "smoke_gpu" {
        Run-InEnv -Role "gpu" -PyArgs @(
            "run.py",
            "--config", "configs/smoke_femnist_dtg.yaml",
            "--set", "device=cuda"
        )
    }

    "mnist_quick_cpu" {
        Run-InEnv -Role "cpu" -PyArgs @(
            "run.py",
            "--config", "configs/mnist_labelflip.yaml",
            "--set",
            "federated.rounds=5",
            "federated.local_epochs=1",
            "federated.num_clients=20",
            "device=cpu"
        )
    }

    "mnist_quick_gpu" {
        Run-InEnv -Role "gpu" -PyArgs @(
            "run.py",
            "--config", "configs/mnist_labelflip.yaml",
            "--set",
            "federated.rounds=5",
            "federated.local_epochs=1",
            "federated.num_clients=20",
            "device=cuda"
        )
    }

    "trend_baseline_cpu" { Run-Manifest -Role "cpu" -ManifestPath "manifests/trend_baselines_quick.yaml" }
    "trend_baseline_gpu" { Run-Manifest -Role "gpu" -ManifestPath "manifests/trend_baselines_quick.yaml" }

    "trend_attack_cpu" { Run-Manifest -Role "cpu" -ManifestPath "manifests/trend_attacks_quick.yaml" }
    "trend_attack_gpu" { Run-Manifest -Role "gpu" -ManifestPath "manifests/trend_attacks_quick.yaml" }

    "trend_cifar_cpu" { Run-Manifest -Role "cpu" -ManifestPath "manifests/trend_cifar_quick.yaml" }
    "trend_cifar_gpu" { Run-Manifest -Role "gpu" -ManifestPath "manifests/trend_cifar_quick.yaml" }

    "paper_main_cpu" { Run-Manifest -Role "cpu" -ManifestPath "manifests/paper_main.yaml" }
    "paper_main_gpu" { Run-Manifest -Role "gpu" -ManifestPath "manifests/paper_main.yaml" }

    "paper_baselines_cpu" { Run-Manifest -Role "cpu" -ManifestPath "manifests/paper_baselines_mnist.yaml" }
    "paper_baselines_gpu" { Run-Manifest -Role "gpu" -ManifestPath "manifests/paper_baselines_mnist.yaml" }

    "paper_strict_backdoor_cpu" { Run-Manifest -Role "cpu" -ManifestPath "manifests/paper_strict_backdoor_v13.yaml" }
    "paper_strict_backdoor_gpu" { Run-Manifest -Role "gpu" -ManifestPath "manifests/paper_strict_backdoor_v13.yaml" }

    "paper_ablation_cpu" { Run-Manifest -Role "cpu" -ManifestPath "manifests/paper_ablation_v13.yaml" }
    "paper_ablation_gpu" { Run-Manifest -Role "gpu" -ManifestPath "manifests/paper_ablation_v13.yaml" }

    "paper_accountability_cpu" { Run-Manifest -Role "cpu" -ManifestPath "manifests/paper_accountability_v13.yaml" }
    "paper_accountability_gpu" { Run-Manifest -Role "gpu" -ManifestPath "manifests/paper_accountability_v13.yaml" }

    "paper_full_cpu" { Run-Manifest -Role "cpu" -ManifestPath "manifests/paper_full_v13.yaml" }
    "paper_full_gpu" { Run-Manifest -Role "gpu" -ManifestPath "manifests/paper_full_v13.yaml" }

    "auto_tune_cpu" {
        $specPath = $Manifest
        if ([string]::IsNullOrWhiteSpace($specPath)) {
            $specPath = "tuning/auto_tune_smoke_femnist.yaml"
        }
        Run-InEnv -Role "cpu" -PyArgs @(
            "scripts/auto_tune.py",
            "--spec", $specPath,
            "--force_device", "cpu"
        )
    }

    "auto_tune_gpu" {
        $specPath = $Manifest
        if ([string]::IsNullOrWhiteSpace($specPath)) {
            $specPath = "tuning/auto_tune_smoke_femnist.yaml"
        }
        Run-InEnv -Role "gpu" -PyArgs @(
            "scripts/auto_tune.py",
            "--spec", $specPath,
            "--force_device", "cuda"
        )
    }

    "summarize" {
        Run-InEnv -Role "cpu" -PyArgs @("scripts/summarize_results.py")
        if (Test-Path (Join-Path $ProjectRoot "scripts\summarize_registry.py")) {
            Run-InEnv -Role "cpu" -PyArgs @("scripts/summarize_registry.py")
        }
    }

    "plot_latest" { Plot-Latest }

    "open_outputs" {
        $outDir = Join-Path $ProjectRoot "outputs"
        if (-not (Test-Path $outDir)) {
            New-Item -ItemType Directory -Path $outDir | Out-Null
        }
        Start-Process explorer.exe $outDir
    }

    "validate" {
        Run-InEnv -Role "cpu" -PyArgs @("scripts/validate_project.py")
    }

    default {
        throw "Unknown action: $Action"
    }
}