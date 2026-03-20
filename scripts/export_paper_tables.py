"""Export submission-oriented tables from run_summary/grouped_summary.

This script is intentionally conservative: it only formats what actually exists
in the run outputs and does not invent missing paper numbers.
"""

from __future__ import annotations

from pathlib import Path
import argparse
import pandas as pd


def fmt(mean, std, digits=2):
    if pd.isna(mean):
        return ''
    if pd.isna(std):
        return f'{mean:.{digits}f}'
    return f'{mean:.{digits}f} ± {std:.{digits}f}'


def build_group_table(df, metric: str, row: str, col: str, filters: dict | None = None):
    work = df.copy()
    for k, v in (filters or {}).items():
        work = work[work[k] == v]
    mean_col = f'{metric}_mean'
    std_col = f'{metric}_std'
    if mean_col not in work.columns:
        return pd.DataFrame()
    work['formatted'] = [fmt(m, s) for m, s in zip(work[mean_col], work.get(std_col, pd.Series([None] * len(work))))]
    return work.pivot_table(index=row, columns=col, values='formatted', aggfunc='first')


def build_run_table(df, rows: list[str], metrics: list[str], filters: dict | None = None):
    work = df.copy()
    for k, v in (filters or {}).items():
        work = work[work[k] == v]
    if len(work) == 0:
        return pd.DataFrame()
    grouped = work.groupby(rows, dropna=False)[metrics].agg(['mean', 'std']).reset_index()
    grouped.columns = ['_'.join([c for c in col if c]) if isinstance(col, tuple) else col for col in grouped.columns]
    return grouped


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run_csv', default='outputs/metrics/run_summary.csv')
    parser.add_argument('--grouped_csv', default='outputs/metrics/grouped_summary.csv')
    parser.add_argument('--outdir', required=True)
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    run_df = pd.read_csv(args.run_csv) if Path(args.run_csv).exists() else pd.DataFrame()
    grouped_df = pd.read_csv(args.grouped_csv) if Path(args.grouped_csv).exists() else pd.DataFrame()

    if len(grouped_df) > 0:
        build_group_table(grouped_df, 'final_clean_accuracy', 'defense', 'dataset').to_csv(outdir / 'table_main_clean_accuracy.csv')
        build_group_table(grouped_df, 'final_robust_accuracy', 'defense', 'dataset').to_csv(outdir / 'table_main_robust_accuracy.csv')
        build_group_table(grouped_df, 'final_backdoor_asr', 'defense', 'dataset').to_csv(outdir / 'table_main_asr.csv')
        build_group_table(grouped_df, 'final_det_auroc', 'defense', 'dataset').to_csv(outdir / 'table_detection_auroc.csv')
        build_group_table(grouped_df, 'final_det_ece', 'defense', 'dataset').to_csv(outdir / 'table_detection_ece.csv')
        build_group_table(grouped_df, 'final_trust_gap', 'defense', 'dataset').to_csv(outdir / 'table_trust_gap.csv')
        build_group_table(grouped_df, 'avg_extra_server_time_ms', 'defense', 'dataset').to_csv(outdir / 'table_overhead_time.csv')

    if len(run_df) > 0:
        metrics = ['final_clean_accuracy', 'final_robust_accuracy', 'final_backdoor_asr']
        pooled = build_run_table(run_df, ['defense'], metrics)
        pooled.to_csv(outdir / 'table_pooled_summary.csv', index=False)

        trust = build_run_table(run_df, ['attack'], ['final_avg_benign_trust', 'final_avg_malicious_trust', 'final_trust_gap', 'final_effective_malicious_weight'])
        trust.to_csv(outdir / 'table_trust_by_attack.csv', index=False)

        ablation = build_run_table(run_df[run_df['defense'] == 'dtg_blockfl'] if 'defense' in run_df.columns else run_df,
                                   ['dataset', 'attack'],
                                   ['final_clean_accuracy', 'final_robust_accuracy', 'final_backdoor_asr', 'final_trust_gap'])
        ablation.to_csv(outdir / 'table_dtg_dataset_attack_summary.csv', index=False)

    print(f'Saved paper tables to {outdir}')


if __name__ == '__main__':
    main()
