"""Compare a metric across multiple JSONL runs.

Supports either explicit input files or glob patterns. When multiple runs share the
same label and rounds, the script draws mean and std shaded bands.
"""

from pathlib import Path
import argparse
import json
from collections import defaultdict
import pandas as pd
import matplotlib.pyplot as plt


def load_jsonl(path: Path) -> pd.DataFrame:
    rows = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return pd.DataFrame(rows)


def collect_files(inputs, patterns):
    files = []
    for fp in inputs or []:
        files.append(Path(fp))
    for pat in patterns or []:
        files.extend(sorted(Path('.').glob(pat)))
    dedup = []
    seen = set()
    for f in files:
        key = str(f.resolve()) if f.exists() else str(f)
        if key not in seen:
            seen.add(key)
            dedup.append(f)
    return dedup


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--inputs', nargs='*', default=[])
    parser.add_argument('--patterns', nargs='*', default=[])
    parser.add_argument('--metric', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--label_mode', choices=['defense', 'experiment_name'], default='defense')
    args = parser.parse_args()

    files = collect_files(args.inputs, args.patterns)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    groups = defaultdict(list)
    for path in files:
        df = load_jsonl(path)
        if len(df) == 0 or args.metric not in df.columns:
            continue
        label = path.stem
        if args.label_mode in df.columns:
            label = str(df[args.label_mode].iloc[-1])
        groups[label].append(df[['round', args.metric]].copy())

    plt.figure(figsize=(7, 4))
    for label, dfs in groups.items():
        merged = None
        for idx, df in enumerate(dfs):
            cur = df.rename(columns={args.metric: f'value_{idx}'})
            merged = cur if merged is None else merged.merge(cur, on='round', how='outer')
        merged = merged.sort_values('round').fillna(method='ffill')
        value_cols = [c for c in merged.columns if c.startswith('value_')]
        y_mean = merged[value_cols].mean(axis=1)
        y_std = merged[value_cols].std(axis=1).fillna(0.0)
        plt.plot(merged['round'], y_mean, linewidth=1.8, label=label)
        if len(value_cols) > 1:
            plt.fill_between(merged['round'], y_mean - y_std, y_mean + y_std, alpha=0.18)

    plt.xlabel('round')
    plt.ylabel(args.metric)
    plt.title(args.metric)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(out_path, dpi=180)
    plt.close()
    print(f'Saved comparison plot to {out_path}')


if __name__ == '__main__':
    main()
