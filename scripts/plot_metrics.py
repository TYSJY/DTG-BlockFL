"""Plot round-wise metrics from one JSONL metrics file."""

from pathlib import Path
import argparse
import json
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


def plot_if_present(df: pd.DataFrame, x: str, y: str, outdir: Path):
    if y not in df.columns:
        return
    plt.figure(figsize=(7, 4))
    plt.plot(df[x], df[y], marker='o', linewidth=1)
    plt.xlabel(x)
    plt.ylabel(y)
    plt.title(y)
    plt.tight_layout()
    plt.savefig(outdir / f'{y}.png', dpi=180)
    plt.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True, help='Path to one JSONL file.')
    parser.add_argument('--outdir', required=True, help='Output directory for PNG figures.')
    args = parser.parse_args()

    input_path = Path(args.input)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    df = load_jsonl(input_path)
    df.to_csv(outdir / 'metrics.csv', index=False)

    for col in [
        'clean_accuracy', 'robust_accuracy', 'clean_loss', 'backdoor_asr',
        'avg_malicious_prob', 'avg_trust', 'avg_benign_trust', 'avg_malicious_trust',
        'trust_gap', 'trust_gap_slope', 'effective_malicious_weight',
        'false_benign_exclusion', 'malicious_survivor_rate',
        'det_auroc', 'det_auprc', 'det_tpr_at_fpr5', 'det_ece',
        'extra_server_time_ms', 'extra_update_bytes_per_client',
        'extra_bytes_per_client_per_round', 'storage_growth_bytes', 'audit_completeness',
        'replay_latency_ms', 'tamper_detectability'
    ]:
        plot_if_present(df, 'round', col, outdir)

    print(f'Saved plots to {outdir}')


if __name__ == '__main__':
    main()
