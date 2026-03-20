# v5 reproducible pack change log

## Added
- pinned `requirements-cpu-pytorch.txt` and `requirements-cu118-pytorch.txt`
- `scripts/validate_project.py` for preflight checks
- `configs/smoke_femnist_dtg.yaml` for a torchvision-free first smoke test
- `WINDOWS_RUN_GUIDE.md`
- manifests:
  - `manifests/paper_main.yaml`
  - `manifests/paper_baselines_mnist.yaml`
  - `manifests/paper_backdoor_subset.yaml`
  - `manifests/paper_ablation_full.yaml`

## Improved
- stricter backdoor evaluation in `src/eval/test_backdoor.py`
- `src/fl/server.py` now logs:
  - `triggered_accuracy_non_target`
  - `triggered_accuracy_all`
  - stronger `robust_accuracy` for backdoor runs
- `fltrust_aggregate` now supports an optional server reference update
- `requirements.txt` is version-pinned
- README updated with reproducibility-oriented instructions

## Verified in container
- `python scripts/validate_project.py`
- `python run.py --config configs/smoke_femnist_dtg.yaml`
