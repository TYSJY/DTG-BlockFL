$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$EnvName = if ($env:DTG_ENV_NAME) { $env:DTG_ENV_NAME } else { "dtgblockfl" }
$PythonVersion = "3.10"
if (-not $env:USE_CUDA) { $env:USE_CUDA = "0" }

try {
    conda --version | Out-Null
} catch {
    Write-Host "Conda was not found. Please install Miniconda/Anaconda first, or use the manual pip instructions in README.md."
    exit 1
}

Write-Host "[1/5] Creating conda environment $EnvName (Python $PythonVersion)"
conda create -n $EnvName python=$PythonVersion -y

Write-Host "[2/5] Upgrading pip inside $EnvName"
conda run -n $EnvName python -m pip install --upgrade pip

if ($env:USE_CUDA -eq "1") {
    Write-Host "[3/5] Installing pinned PyTorch CUDA 11.8 wheels"
    conda run -n $EnvName pip install -r requirements-cu118-pytorch.txt
} else {
    Write-Host "[3/5] Installing pinned PyTorch CPU wheels"
    conda run -n $EnvName pip install -r requirements-cpu-pytorch.txt
}

Write-Host "[4/5] Installing project dependencies"
conda run -n $EnvName pip install -r requirements.txt

Write-Host "[5/5] Installing optional useful packages"
conda run -n $EnvName pip install jupyter ipykernel opencv-python

Write-Host "Done."
Write-Host "Open a new shell, then run: conda activate $EnvName"
Write-Host "Tip: USE_CUDA defaults to 0 for a safer first run. Set USE_CUDA=1 before running this script if you want CUDA 11.8."
