# Paper-to-Code Mapping

This repository contains two layers of content:

1. **Core method implementation** used to run DTG-BlockFL and baseline comparisons.
2. **Paper orchestration assets** used to organize experiments, summarize results, and audit what has or has not been reproduced.

## 1) Core DTG-BlockFL implementation

- update feature extraction, including explicit temporal fluctuation `h_i^(t)` → `src/defenses/dtg_blockfl/features.py`
- anomaly scoring / malicious probability → `src/defenses/dtg_blockfl/anomaly.py`
- graph construction / graph consistency → `src/defenses/dtg_blockfl/graph.py`
- trust update logic → `src/defenses/dtg_blockfl/trust.py`
- survivor filtering / trust-weighted aggregation → `src/defenses/dtg_blockfl/aggregate.py`
- full DTG execution wrapper → `src/defenses/dtg_blockfl/pipeline.py`
- federated orchestration → `src/fl/server.py`, `src/fl/client.py`, `src/fl/sampler.py`
- append-only audit metadata → `src/audit/metadata_logger.py`, `src/audit/pseudo_chain.py`

## 2) Baselines included in this repository

### Classical / direct reference aggregators
- FedAvg → `src/defenses/fedavg.py`
- Median / Trimmed Mean / Krum / RFA → `src/defenses/robust.py`

### Paper-faithful in-repo re-implementations
- FLDetector → `src/defenses/advanced.py::FLDetectorPipeline`
- AlignIns → `src/defenses/advanced.py::alignins_aggregate`
- MARS → `src/defenses/advanced.py::mars_aggregate`
- D-Byz-SGDM / DeMoA-style delayed momentum aggregation → `src/defenses/advanced.py::DByzSGDMPipeline`

### Compact comparison implementations
- FLTrust-style / CONTRA-style / FLEST-style → `src/defenses/advanced.py`

## 3) Paper execution and audit tooling

- batch manifest launcher → `scripts/launch_experiments.py`
- result summarization → `scripts/summarize_results.py`
- paper-table export → `scripts/export_paper_tables.py`
- paper coverage audit → `scripts/check_paper_coverage.py`
- reproducibility / paper asset collection → `scripts/collect_paper_artifacts.py`
- paper manifest generation → `scripts/build_paper_manifests.py`

## 4) Suggested wording in the paper / repository

Use the following wording to stay aligned with the current codebase state:

- DTG-BlockFL: **implemented in this repository**
- advanced baselines upgraded here: **paper-faithful in-repo re-implementations**
- lightweight variants still kept for convenience: **compact baseline-style implementations**
- blockchain layer: **lightweight pseudo-chain metadata logging / audit prototype**
- paper tables: **must be generated from run outputs under `outputs/metrics/`**, not hand-copied into the repository
