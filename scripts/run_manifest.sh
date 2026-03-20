#!/usr/bin/env bash
set -euo pipefail
python scripts/launch_experiments.py --manifest "$1" --max_workers "${2:-1}"
