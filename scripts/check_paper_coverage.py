"""Audit whether run_summary.csv covers the intended paper experiment matrix."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import pandas as pd

EXPECTED_DATASETS = ['mnist', 'fashion_mnist', 'cifar10', 'femnist', 'cifar100']
EXPECTED_ATTACKS = ['label_flip', 'gaussian_poison', 'model_replacement', 'backdoor', 'stealth_backdoor', 'slow_drift']
EXPECTED_MAIN_DEFENSES = ['fedavg', 'krum', 'median', 'trimmed_mean', 'rfa', 'fltrust', 'fldetector', 'contra', 'flest', 'd_byz_sgdm', 'dtg_blockfl']
EXPECTED_STRICT_DEFENSES = ['fldetector', 'alignins', 'mars', 'dtg_blockfl']
EXPECTED_SEEDS = [41, 42, 43, 44, 45]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run_csv', default='outputs/metrics/run_summary.csv')
    parser.add_argument('--report_out', default='outputs/registry/paper_coverage_report.json')
    args = parser.parse_args()

    run_csv = Path(args.run_csv)
    if not run_csv.exists():
        raise FileNotFoundError(run_csv)

    df = pd.read_csv(run_csv)
    if len(df) == 0:
        report = {'status': 'empty', 'missing': 'all', 'rows': 0}
    else:
        records = []
        observed = set(zip(df['dataset'].astype(str), df['attack'].astype(str), df['defense'].astype(str), df['seed'].astype(int)))
        missing_main = []
        for dataset in EXPECTED_DATASETS:
            for attack in EXPECTED_ATTACKS:
                for defense in EXPECTED_MAIN_DEFENSES:
                    for seed in EXPECTED_SEEDS:
                        item = (dataset, attack, defense, seed)
                        if item not in observed:
                            missing_main.append(item)
        strict_scope = df[df['dataset'].isin(['cifar10', 'cifar100']) & df['attack'].isin(['backdoor', 'stealth_backdoor'])]
        strict_observed = set(zip(strict_scope['dataset'].astype(str), strict_scope['attack'].astype(str), strict_scope['defense'].astype(str), strict_scope['seed'].astype(int)))
        missing_strict = []
        for dataset in ['cifar10', 'cifar100']:
            for attack in ['backdoor', 'stealth_backdoor']:
                for defense in EXPECTED_STRICT_DEFENSES:
                    for seed in EXPECTED_SEEDS:
                        item = (dataset, attack, defense, seed)
                        if item not in strict_observed:
                            missing_strict.append(item)

        report = {
            'status': 'ok' if not missing_main else 'incomplete',
            'rows': int(len(df)),
            'coverage': {
                'datasets_present': sorted(df['dataset'].dropna().astype(str).unique().tolist()),
                'attacks_present': sorted(df['attack'].dropna().astype(str).unique().tolist()),
                'defenses_present': sorted(df['defense'].dropna().astype(str).unique().tolist()),
                'seeds_present': sorted(df['seed'].dropna().astype(int).unique().tolist()),
            },
            'missing_main_count': len(missing_main),
            'missing_strict_count': len(missing_strict),
            'missing_main_examples': [list(x) for x in missing_main[:50]],
            'missing_strict_examples': [list(x) for x in missing_strict[:50]],
        }

    out = Path(args.report_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
