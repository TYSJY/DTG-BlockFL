# Changelog v16 — Fidelity Upgrade

## Upgraded baselines
- Replaced the previous one-shot FLDetector approximation with a stateful paper-faithful re-implementation.
- Replaced AlignIns-style weighting with TDA + MPSA + MZ-score filtering.
- Replaced MARS-style norm screening with concentrated backdoor-energy proxy extraction plus Wasserstein clustering.
- Replaced the old momentum heuristic for D-Byz-SGDM with delayed per-client cached momentum aggregation under partial participation.

## DTG change
- Added an explicit temporal fluctuation feature `h_i^(t)` into DTG feature extraction and anomaly scoring.
- Expanded DTG lambda weights from 4 entries to 5 entries while keeping backward compatibility if older configs are still loaded.
