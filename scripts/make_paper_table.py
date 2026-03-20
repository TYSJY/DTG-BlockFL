"""Create publication-friendly comparison tables from grouped_summary.csv."""

from pathlib import Path
import argparse
import pandas as pd


def fmt(mean, std, digits=2):
    if pd.isna(mean):
        return ''
    if pd.isna(std):
        return f"{mean:.{digits}f}"
    return f"{mean:.{digits}f} ± {std:.{digits}f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--grouped_csv', required=True)
    parser.add_argument('--metric', default='final_clean_accuracy')
    parser.add_argument('--row', default='defense')
    parser.add_argument('--col', default='dataset')
    parser.add_argument('--filter_attack', default='')
    parser.add_argument('--out_csv', required=True)
    args = parser.parse_args()

    df = pd.read_csv(args.grouped_csv)
    if args.filter_attack:
        df = df[df['attack'] == args.filter_attack]

    mean_col = f"{args.metric}_mean"
    std_col = f"{args.metric}_std"
    df['formatted'] = [fmt(m, s) for m, s in zip(df[mean_col], df.get(std_col, pd.Series([None] * len(df))))]

    table = df.pivot_table(index=args.row, columns=args.col, values='formatted', aggfunc='first')
    out = Path(args.out_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out)
    print(f"Saved paper table to {out}")


if __name__ == '__main__':
    main()
