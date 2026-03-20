#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

ENV_NAME="dtgblockfl"
PYTHON_VERSION="3.10"
USE_CUDA="${USE_CUDA:-0}"

if ! command -v conda >/dev/null 2>&1; then
  echo "Conda was not found. Please install Miniconda/Anaconda first, or follow the manual pip instructions in README.md."
  exit 1
fi

echo "[1/4] Creating conda environment ${ENV_NAME}"
conda create -n "$ENV_NAME" python="$PYTHON_VERSION" -y

source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate "$ENV_NAME"

if [[ "$USE_CUDA" == "1" ]]; then
  echo "[2/4] Installing pinned PyTorch CUDA 11.8 wheels"
  pip install -r requirements-cu118-pytorch.txt
else
  echo "[2/4] Installing pinned PyTorch CPU wheels"
  pip install -r requirements-cpu-pytorch.txt
fi

echo "[3/4] Installing project dependencies"
pip install -r requirements.txt

echo "[4/4] Installing optional useful packages"
pip install jupyter ipykernel opencv-python

echo "Done. Activate with: conda activate ${ENV_NAME}"
echo "Tip: USE_CUDA defaults to 0 for a safer first run. Set USE_CUDA=1 if you want CUDA 11.8."
