"""Summarize the batch registry produced by launch_experiments.py."""

from pathlib import Path
import argparse
import json
import pandas as pd


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--registry', default='outputs/registry/batch_runs.jsonl')
    parser.add_argument('--out_csv', default='outputs/registry/batch_runs.csv')
    args = parser.parse_args()

    rows = []
    registry = Path(args.registry)
    if registry.exists():
        with open(registry, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    df = pd.DataFrame(rows)
    out = Path(args.out_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f'Saved registry summary to {out}')
    if len(df) > 0 and 'returncode' in df.columns:
        print(df['returncode'].value_counts(dropna=False).sort_index())


if __name__ == '__main__':
    main()
