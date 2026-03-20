"""Collect run summaries, manifests, tables, and coverage reports into one paper_artifacts folder."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TO_COPY = [
    'README.md',
    'docs/05_policy/READINESS_GAP_CN.md',
    'docs/02_experiments/EXECUTION_ROADMAP_CN.md',
    'docs/01_project/paper_to_code_mapping.md',
    'docs/05_policy/baseline_fidelity_policy.md',
    'manifests/paper_full_v13.yaml',
    'manifests/paper_strict_backdoor_v13.yaml',
    'manifests/paper_ablation_v13.yaml',
    'manifests/paper_accountability_v13.yaml',
    'outputs/metrics/run_summary.csv',
    'outputs/metrics/grouped_summary.csv',
    'outputs/registry/paper_coverage_report.json',
]

OPTIONAL_DIRS = [
    'outputs/paper_tables',
    'outputs/figures',
]


def copy_path(src: Path, dest_root: Path):
    rel = src.relative_to(ROOT)
    dest = dest_root / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(src, dest)
    else:
        shutil.copy2(src, dest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dest', default='paper_artifacts')
    args = parser.parse_args()

    dest_root = ROOT / args.dest
    dest_root.mkdir(parents=True, exist_ok=True)

    for rel in TO_COPY:
        src = ROOT / rel
        if src.exists():
            copy_path(src, dest_root)

    for rel in OPTIONAL_DIRS:
        src = ROOT / rel
        if src.exists():
            copy_path(src, dest_root)

    print(f'Collected paper artifacts into {dest_root}')


if __name__ == '__main__':
    main()
