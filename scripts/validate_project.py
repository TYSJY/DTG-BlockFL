"""Preflight validation for the DTG-BlockFL reproduction package."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import yaml

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_DIRS = [
    ROOT / 'configs',
    ROOT / 'src',
    ROOT / 'scripts',
    ROOT / 'manifests',
    ROOT / 'docs',
]

REQUIRED_FILES = [
    ROOT / 'README.md',
    ROOT / 'scripts' / 'build_paper_manifests.py',
    ROOT / 'scripts' / 'check_paper_coverage.py',
    ROOT / 'scripts' / 'collect_paper_artifacts.py',
]

ALTERNATIVE_FILE_GROUPS = [
    [ROOT / 'docs' / 'paper_to_code_mapping.md', ROOT / 'docs' / '01_project' / 'paper_to_code_mapping.md'],
    [ROOT / 'docs' / 'baseline_fidelity_policy.md', ROOT / 'docs' / '05_policy' / 'baseline_fidelity_policy.md'],
]


def load_yaml(path: Path):
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def check_config(path: Path):
    cfg = load_yaml(path)
    problems = []
    for key in ['dataset', 'federated', 'attack', 'defense', 'model']:
        if key not in cfg:
            problems.append(f'missing top-level key: {key}')
    if 'dataset' in cfg and 'name' not in cfg['dataset']:
        problems.append('dataset.name missing')
    if 'federated' in cfg and int(cfg['federated'].get('num_clients', 0)) <= 0:
        problems.append('federated.num_clients must be > 0')
    return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config_glob', default='configs/*.yaml')
    parser.add_argument('--json_out', default='outputs/registry/preflight_report.json')
    args = parser.parse_args()

    report = {'dirs': {}, 'files': {}, 'configs': {}}
    ok = True

    for d in REQUIRED_DIRS:
        exists = d.exists()
        report['dirs'][str(d.relative_to(ROOT))] = exists
        ok = ok and exists

    for fp in REQUIRED_FILES:
        exists = fp.exists()
        report['files'][str(fp.relative_to(ROOT))] = exists
        ok = ok and exists

    for group in ALTERNATIVE_FILE_GROUPS:
        exists = any(fp.exists() for fp in group)
        key = ' OR '.join(str(fp.relative_to(ROOT)) for fp in group)
        report['files'][key] = exists
        ok = ok and exists

    for fp in sorted(ROOT.glob(args.config_glob)):
        problems = check_config(fp)
        report['configs'][str(fp.relative_to(ROOT))] = problems
        ok = ok and (len(problems) == 0)

    out = ROOT / args.json_out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not ok:
        sys.exit(1)


if __name__ == '__main__':
    main()
