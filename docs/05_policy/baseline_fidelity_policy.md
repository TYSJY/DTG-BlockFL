# Baseline Fidelity Policy

This repository now separates baselines into three categories.

## Category A: direct in-repo reference implementations

These are implemented transparently in this repository and are suitable for reproducible reference comparison:
- FedAvg
- Krum
- Median
- Trimmed Mean
- RFA

## Category B: paper-faithful in-repo re-implementations

The following methods are not vendored from the authors' full projects, but their
core decision rules now follow the corresponding papers closely enough for a
much stricter reproduction workflow than the old one-shot approximations:
- FLDetector → temporal consistency, historical prediction, suspicious-score averaging, gap-style clustering, robust survivor aggregation
- AlignIns → TDA + MPSA + MZ-score filtering
- MARS → concentrated backdoor-energy proxy + Wasserstein clustering
- D-Byz-SGDM / DeMoA-style → delayed per-client cached momentum under partial participation

Recommended wording:
- "paper-faithful re-implementation"
- "in-repo faithful reproduction"

Avoid claiming:
- "official code"
- "vendor drop-in"

unless the original external repositories are actually imported verbatim.

## Category C: compact baseline-style variants

These remain lighter comparison references in `src/defenses/advanced.py`:
- FLTrust-style
- CONTRA-style
- FLEST-style

They are still useful for:
- pipeline debugging
- ablation-oriented comparison
- trend exploration

## Submission recommendation

For a paper submission, the safest wording is:
1. reference implementations for classical robust aggregators;
2. paper-faithful in-repo re-implementations for FLDetector / AlignIns / MARS / D-Byz-SGDM;
3. compact baseline-style variants for any remaining lightweight comparisons.
