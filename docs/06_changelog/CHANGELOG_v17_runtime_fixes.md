# v17 runtime fixes

## Fixed
- DTG aggregation now skips non-floating state entries such as BatchNorm counters.
- Client training now uses `drop_last=True` when needed to avoid BatchNorm crashes on singleton batches.
- Floating-only flatten/apply helpers were aligned across DTG, FedAvg, robust aggregators, and advanced baselines.
- Non-floating update entries are zeroed at the client and ignored by update-space attacks.
- Experiment naming now auto-injects the active defense name, reducing confusion during manual pilot runs.

## Expected effect
- CIFAR / ResNet pilots should no longer crash on `num_batches_tracked` dtype issues.
- CIFAR / ResNet pilots should no longer crash on `Expected more than 1 value per channel` from singleton mini-batches.
- Manual `--set defense.name=...` pilot runs now produce names that match the actual defense more closely, even without an extra `--tag`.
