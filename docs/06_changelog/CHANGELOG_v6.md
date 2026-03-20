# CHANGELOG v6

## Goal
Make the pack more practical for one target: run DTG-BlockFL reliably and obtain most trend-style experiments.

## Key fixes
- setup scripts now use pinned PyTorch requirement files instead of unpinned wheel installs
- added `scripts/doctor.py` for runtime/environment checks and optional smoke run
- Dirichlet partition now rebalances to avoid zero-sample clients
- client training now handles empty local datasets safely
- DTG pipeline now uses `temporal_window` through rolling loss history
- launcher now supports per-experiment `base_config`
- added quick manifests for baselines, attacks, and CIFAR trend runs
- Windows guide rewritten around a CPU-first, trend-first workflow
