"""Summarize per-round JSONL logs into run-level and grouped CSV tables."""

from pathlib import Path
import argparse
import json
import pandas as pd


NUMERIC_CANDIDATES = [
    'final_clean_accuracy', 'best_clean_accuracy', 'final_robust_accuracy', 'best_robust_accuracy',
    'final_clean_loss', 'final_backdoor_asr', 'final_avg_malicious_prob', 'final_avg_trust',
    'final_avg_benign_trust', 'final_avg_malicious_trust', 'final_trust_gap', 'max_trust_gap',
    'final_trust_gap_slope', 'final_effective_malicious_weight', 'min_effective_malicious_weight',
    'final_false_benign_exclusion', 'final_malicious_survivor_rate',
    'final_det_auroc', 'best_det_auroc', 'final_det_auprc', 'best_det_auprc',
    'final_det_tpr_at_fpr5', 'final_det_ece',
    'avg_extra_server_time_ms', 'avg_extra_update_bytes_per_client',
    'final_extra_bytes_per_client_per_round', 'final_storage_growth_bytes',
    'final_audit_completeness', 'final_replay_latency_ms', 'final_tamper_detectability',
]


def load_rows(path: Path):
    rows = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def build_run_summary(rows, filename):
    if not rows:
        return None
    df = pd.DataFrame(rows)
    last = df.iloc[-1].to_dict()
    out = {
        'file': filename,
        'experiment_name': last.get('experiment_name'),
        'seed': last.get('seed'),
        'dataset': last.get('dataset'),
        'attack': last.get('attack'),
        'defense': last.get('defense'),
        'final_round': last.get('round'),
        'final_clean_accuracy': last.get('clean_accuracy'),
        'best_clean_accuracy': df['clean_accuracy'].max() if 'clean_accuracy' in df else None,
        'final_robust_accuracy': last.get('robust_accuracy'),
        'best_robust_accuracy': df['robust_accuracy'].max() if 'robust_accuracy' in df else None,
        'final_clean_loss': last.get('clean_loss'),
        'final_backdoor_asr': last.get('backdoor_asr'),
        'final_avg_malicious_prob': last.get('avg_malicious_prob'),
        'final_avg_trust': last.get('avg_trust'),
        'final_avg_benign_trust': last.get('avg_benign_trust'),
        'final_avg_malicious_trust': last.get('avg_malicious_trust'),
        'final_trust_gap': last.get('trust_gap'),
        'max_trust_gap': df['trust_gap'].max() if 'trust_gap' in df else None,
        'final_trust_gap_slope': last.get('trust_gap_slope'),
        'final_effective_malicious_weight': last.get('effective_malicious_weight'),
        'min_effective_malicious_weight': df['effective_malicious_weight'].min() if 'effective_malicious_weight' in df else None,
        'final_false_benign_exclusion': last.get('false_benign_exclusion'),
        'final_malicious_survivor_rate': last.get('malicious_survivor_rate'),
        'final_det_auroc': last.get('det_auroc'),
        'best_det_auroc': df['det_auroc'].max() if 'det_auroc' in df else None,
        'final_det_auprc': last.get('det_auprc'),
        'best_det_auprc': df['det_auprc'].max() if 'det_auprc' in df else None,
        'final_det_tpr_at_fpr5': last.get('det_tpr_at_fpr5'),
        'final_det_ece': last.get('det_ece'),
        'avg_extra_server_time_ms': df['extra_server_time_ms'].mean() if 'extra_server_time_ms' in df else None,
        'avg_extra_update_bytes_per_client': df['extra_update_bytes_per_client'].mean() if 'extra_update_bytes_per_client' in df else None,
        'final_extra_bytes_per_client_per_round': last.get('extra_bytes_per_client_per_round'),
        'final_storage_growth_bytes': last.get('storage_growth_bytes'),
        'final_audit_completeness': last.get('audit_completeness'),
        'final_replay_latency_ms': last.get('replay_latency_ms'),
        'final_tamper_detectability': last.get('tamper_detectability'),
    }
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--metrics_dir', default='outputs/metrics')
    parser.add_argument('--pattern', default='*.jsonl')
    parser.add_argument('--out_csv', default='outputs/metrics/run_summary.csv')
    parser.add_argument('--group_out_csv', default='outputs/metrics/grouped_summary.csv')
    parser.add_argument('--group_by', nargs='+', default=['dataset', 'attack', 'defense'])
    args = parser.parse_args()

    metrics_dir = Path(args.metrics_dir)
    run_rows = []
    for fp in sorted(metrics_dir.glob(args.pattern)):
        rows = load_rows(fp)
        summary = build_run_summary(rows, fp.name)
        if summary is not None:
            run_rows.append(summary)

    run_df = pd.DataFrame(run_rows)
    out_csv = Path(args.out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    run_df.to_csv(out_csv, index=False)

    if len(run_df) > 0:
        numeric_cols = [c for c in NUMERIC_CANDIDATES if c in run_df.columns]
        agg = {c: ['mean', 'std', 'count'] for c in numeric_cols}
        grouped = run_df.groupby(args.group_by, dropna=False).agg(agg)
        grouped.columns = ['{}_{}'.format(a, b) for a, b in grouped.columns]
        grouped = grouped.reset_index()
    else:
        grouped = pd.DataFrame()

    group_out_csv = Path(args.group_out_csv)
    group_out_csv.parent.mkdir(parents=True, exist_ok=True)
    grouped.to_csv(group_out_csv, index=False)
    print(f'Saved run summary to {out_csv}')
    print(f'Saved grouped summary to {group_out_csv}')


if __name__ == '__main__':
    main()
