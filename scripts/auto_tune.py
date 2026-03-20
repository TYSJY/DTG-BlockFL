"""Stage-wise constrained auto tuning for DTG-BlockFL experiments.

Usage:
    python scripts/auto_tune.py --spec tuning/auto_tune_smoke_femnist.yaml
    python scripts/auto_tune.py --spec tuning/auto_tune_mnist_quick.yaml --force_device cpu
    python scripts/auto_tune.py --spec tuning/auto_tune_mnist_quick.yaml --dry_run
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
import random
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.common.utils import load_yaml, apply_overrides  # noqa: E402
from summarize_results import build_run_summary, load_rows  # noqa: E402
from run import build_experiment_name  # noqa: E402

VALID_OPS = {">", ">=", "<", "<=", "==", "!=", "in"}


@dataclass
class StageContext:
    name: str
    stage_dir: Path
    trials_df: pd.DataFrame
    top_df: pd.DataFrame
    feasible_df: pd.DataFrame
    all_df: pd.DataFrame


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True, help="Path to tuning YAML spec.")
    parser.add_argument("--max_workers", type=int, default=0, help="Override stage/global max_workers when > 0.")
    parser.add_argument("--force_device", default="", help="cpu or cuda. Overrides spec/global force_device.")
    parser.add_argument("--dry_run", action="store_true", help="Build plans and reports without executing training.")
    return parser.parse_args()


def ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


def save_yaml(path: Path, data: Any):
    ensure_dir(path.parent)
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)


def save_jsonl(path: Path, rows: list[dict]):
    ensure_dir(path.parent)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def dict_to_override_list(d: dict | None):
    items = []
    for k, v in (d or {}).items():
        if isinstance(v, (dict, list)):
            items.append(f"{k}={json.dumps(v, ensure_ascii=False)}")
        else:
            items.append(f"{k}={v}")
    return items


def expand_search_space(search_space: dict | None) -> list[dict]:
    if not search_space:
        return [{}]
    keys = list(search_space.keys())
    values = [search_space[k] for k in keys]
    return [dict(zip(keys, combo)) for combo in itertools.product(*values)]


def sample_if_needed(items: list[Any], max_trials: int | None, seed: int):
    if not max_trials or len(items) <= max_trials:
        return items
    rng = random.Random(seed)
    return rng.sample(items, max_trials)


def round_if_float(value: Any, digits: int = 8):
    if isinstance(value, float):
        return round(value, digits)
    return value


def dedupe_override_dicts(dicts: list[dict]) -> list[dict]:
    seen = set()
    out = []
    for item in dicts:
        frozen = json.dumps(item, sort_keys=True, ensure_ascii=False)
        if frozen not in seen:
            seen.add(frozen)
            out.append(item)
    return out


def clamp_and_cast(value: Any, rule: dict):
    if isinstance(value, (int, float)):
        if "min" in rule:
            value = max(value, rule["min"])
        if "max" in rule:
            value = min(value, rule["max"])
    cast = rule.get("cast", "")
    if cast == "int":
        value = int(round(float(value)))
    elif cast == "float":
        value = float(value)
    return round_if_float(value)


def build_refine_trials(source_df: pd.DataFrame, stage: dict) -> list[dict]:
    if source_df is None or len(source_df) == 0:
        return []

    source_top_k = int(stage.get("source_top_k", 1))
    strategy = str(stage.get("strategy", "one_at_a_time")).lower()
    include_parent = bool(stage.get("include_parent", True))
    refine_keys = stage.get("refine_keys", {}) or {}
    selected = source_df.sort_values("rank", ascending=True).head(source_top_k)

    generated = []
    for _, row in selected.iterrows():
        base_overrides = json.loads(row["overrides_json"])
        parent_id = row["trial_id"]
        if include_parent:
            generated.append({"overrides": dict(base_overrides), "parent_trial_id": parent_id})

        if strategy == "cartesian":
            keys = list(refine_keys.keys())
            value_lists = []
            for key in keys:
                if key not in base_overrides:
                    value_lists.append([None])
                    continue
                rule = refine_keys[key]
                base_val = base_overrides[key]
                vals = [clamp_and_cast(base_val + delta, rule) for delta in rule.get("deltas", [0])]
                value_lists.append(sorted(set(vals)))
            for combo in itertools.product(*value_lists):
                new_overrides = dict(base_overrides)
                for key, value in zip(keys, combo):
                    if value is not None:
                        new_overrides[key] = value
                generated.append({"overrides": new_overrides, "parent_trial_id": parent_id})
        else:
            for key, rule in refine_keys.items():
                if key not in base_overrides:
                    continue
                base_val = base_overrides[key]
                for delta in rule.get("deltas", [0]):
                    new_overrides = dict(base_overrides)
                    new_overrides[key] = clamp_and_cast(base_val + delta, rule)
                    generated.append({"overrides": new_overrides, "parent_trial_id": parent_id})

    deduped = dedupe_override_dicts([x["overrides"] for x in generated])
    mapping = {json.dumps(x["overrides"], sort_keys=True, ensure_ascii=False): x.get("parent_trial_id") for x in generated}
    return [{"overrides": d, "parent_trial_id": mapping.get(json.dumps(d, sort_keys=True, ensure_ascii=False))} for d in deduped]


def load_final_cfg(base_config: str, overrides: dict):
    cfg = load_yaml(base_config)
    return apply_overrides(cfg, dict_to_override_list(overrides))


def build_expected_metric_file(base_config: str, overrides: dict, tag: str) -> str:
    cfg = load_final_cfg(base_config, overrides)
    exp_name = build_experiment_name(cfg, base_config, tag)
    return f"{exp_name}.jsonl"


def build_stage_trials(stage: dict, contexts: dict[str, StageContext], spec_seed: int) -> list[dict]:
    mode = str(stage.get("mode", "grid")).lower()
    base_config = stage["base_config"]
    common = dict(stage.get("common_overrides", {}) or {})

    if mode == "grid":
        combos = expand_search_space(stage.get("search_space"))
        combos = sample_if_needed(combos, stage.get("max_trials"), seed=spec_seed)
        trials = [{"overrides": {**common, **combo}, "parent_trial_id": None} for combo in combos]
    elif mode == "refine_topk":
        source_stage = stage.get("source_stage") or (list(contexts.keys())[-1] if contexts else None)
        if not source_stage:
            raise ValueError(f"Stage {stage['name']} requires source_stage or a previous stage.")
        source_ctx = contexts.get(source_stage)
        if source_ctx is None:
            raise ValueError(f"Stage {stage['name']} could not find source stage: {source_stage}")
        refined = build_refine_trials(source_ctx.top_df, stage)
        refined = sample_if_needed(refined, stage.get("max_trials"), seed=spec_seed)
        trials = []
        for item in refined:
            merged = dict(item["overrides"])
            merged.update(common)
            trials.append({"overrides": merged, "parent_trial_id": item.get("parent_trial_id")})
    else:
        raise ValueError(f"Unsupported stage mode: {mode}")

    out = []
    for idx, item in enumerate(trials, start=1):
        out.append({
            "trial_id": f"{stage['name']}_t{idx:04d}",
            "stage": stage["name"],
            "base_config": base_config,
            "parent_trial_id": item.get("parent_trial_id"),
            "overrides": item["overrides"],
        })
    return out


def build_run_plan_for_stage(stage: dict, trial_rows: list[dict], force_device: str) -> list[dict]:
    seeds = stage.get("seeds", [42])
    plan = []
    for trial in trial_rows:
        for seed in seeds:
            overrides = dict(trial["overrides"])
            overrides["seed"] = seed
            if force_device:
                overrides["device"] = force_device
            tag = f"autotune_{trial['trial_id']}"
            metric_file = build_expected_metric_file(trial["base_config"], overrides, tag)
            plan.append({
                "stage": trial["stage"],
                "trial_id": trial["trial_id"],
                "parent_trial_id": trial.get("parent_trial_id"),
                "base_config": trial["base_config"],
                "seed": seed,
                "tag": tag,
                "overrides": overrides,
                "metric_file": metric_file,
            })
    return plan


def execute_run(item: dict, dry_run: bool = False) -> dict:
    cmd = [sys.executable, "run.py", "--config", item["base_config"], "--tag", item["tag"], "--set"]
    cmd.extend(dict_to_override_list(item["overrides"]))
    started = time.time()
    if dry_run:
        return {"returncode": 0, "duration_sec": 0.0, "stdout_tail": "DRY RUN", "stderr_tail": "", "cmd": cmd}
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=PROJECT_ROOT)
    return {
        "returncode": proc.returncode,
        "duration_sec": round(time.time() - started, 3),
        "stdout_tail": "\n".join(proc.stdout.splitlines()[-10:]),
        "stderr_tail": "\n".join(proc.stderr.splitlines()[-20:]),
        "cmd": cmd,
    }


def run_stage_plan(plan: list[dict], max_workers: int, dry_run: bool, registry_path: Path):
    rows = []
    ensure_dir(registry_path.parent)

    def record(row: dict):
        rows.append(row)
        with open(registry_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    if max_workers <= 1:
        for item in plan:
            record({**item, **execute_run(item, dry_run=dry_run)})
    else:
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            fut_map = {ex.submit(execute_run, item, dry_run): item for item in plan}
            for fut in as_completed(fut_map):
                item = fut_map[fut]
                record({**item, **fut.result()})
    return rows


def enrich_run_records_with_metrics(run_records: list[dict], dry_run: bool) -> pd.DataFrame:
    rows = []
    metrics_dir = PROJECT_ROOT / "outputs" / "metrics"
    for record in run_records:
        metric_path = metrics_dir / record["metric_file"]
        summary = None
        metric_exists = metric_path.exists()
        if (not dry_run) and record.get("returncode", 1) == 0 and metric_exists:
            try:
                summary = build_run_summary(load_rows(metric_path), metric_path.name)
            except Exception as exc:
                summary = {"metric_parse_error": str(exc)}
        base = {
            "stage": record["stage"],
            "trial_id": record["trial_id"],
            "parent_trial_id": record.get("parent_trial_id"),
            "base_config": record["base_config"],
            "seed": record["seed"],
            "tag": record["tag"],
            "returncode": record.get("returncode"),
            "duration_sec": record.get("duration_sec"),
            "metric_file": record["metric_file"],
            "metric_exists": metric_exists if not dry_run else False,
            "succeeded": bool(record.get("returncode", 1) == 0 and (metric_exists or dry_run)),
            "overrides_json": json.dumps(record["overrides"], ensure_ascii=False, sort_keys=True),
            "stdout_tail": record.get("stdout_tail", ""),
            "stderr_tail": record.get("stderr_tail", ""),
            "cmd": " ".join(record.get("cmd", [])),
        }
        if summary:
            base.update(summary)
        rows.append(base)
    return pd.DataFrame(rows)


def compare_value(lhs: Any, op: str, rhs: Any) -> bool:
    if op == ">":
        return lhs > rhs
    if op == ">=":
        return lhs >= rhs
    if op == "<":
        return lhs < rhs
    if op == "<=":
        return lhs <= rhs
    if op == "==":
        return lhs == rhs
    if op == "!=":
        return lhs != rhs
    if op == "in":
        return lhs in rhs
    raise ValueError(f"Unsupported operator: {op}")


def apply_constraints_and_score(trial_df: pd.DataFrame, stage: dict) -> pd.DataFrame:
    constraints = stage.get("constraints") or []
    terms = ((stage.get("score") or {}).get("terms") or [])
    feasible_flags, reasons, scores = [], [], []

    for _, row in trial_df.iterrows():
        feasible = True
        row_reasons = []

        if float(row.get("success_rate", 0.0)) < 1.0:
            feasible = False
            row_reasons.append("not_all_runs_succeeded")

        for c in constraints:
            metric_col = c["metric"] if c["metric"].endswith("_mean") else f"{c['metric']}_mean"
            lhs = row.get(metric_col)
            if pd.isna(lhs):
                feasible = False
                row_reasons.append(f"missing:{metric_col}")
                continue
            if not compare_value(lhs, c["op"], c.get("value")):
                feasible = False
                row_reasons.append(f"{metric_col}{c['op']}{c.get('value')}")

        score = 0.0
        missing_score = False
        for t in terms:
            metric_col = t["metric"] if t["metric"].endswith("_mean") else f"{t['metric']}_mean"
            value = row.get(metric_col)
            if pd.isna(value):
                missing_score = True
                row_reasons.append(f"missing_score:{metric_col}")
                continue
            contribution = float(value)
            if str(t.get("goal", "max")).lower() == "min":
                contribution = -contribution
            score += float(t.get("weight", 1.0)) * contribution
        if terms and missing_score:
            feasible = False
            score = float("-inf")

        feasible_flags.append(feasible)
        reasons.append(";".join(row_reasons))
        scores.append(score)

    out = trial_df.copy()
    out["feasible"] = feasible_flags
    out["feasibility_reason"] = reasons
    out["score"] = scores
    return out


def aggregate_stage_trials(run_df: pd.DataFrame, stage: dict) -> pd.DataFrame:
    if len(run_df) == 0:
        return pd.DataFrame()

    exclude = {
        "stage", "trial_id", "parent_trial_id", "base_config", "seed", "tag", "metric_file",
        "overrides_json", "stdout_tail", "stderr_tail", "cmd", "file", "experiment_name", "dataset",
        "attack", "defense",
    }
    numeric_cols = [c for c in run_df.columns if c not in exclude and pd.api.types.is_numeric_dtype(run_df[c])]

    rows = []
    for trial_id, grp in run_df.groupby("trial_id", dropna=False):
        row = {
            "trial_id": trial_id,
            "stage": grp["stage"].iloc[0],
            "parent_trial_id": grp["parent_trial_id"].iloc[0],
            "base_config": grp["base_config"].iloc[0],
            "overrides_json": grp["overrides_json"].iloc[0],
            "num_runs": int(len(grp)),
            "num_success_runs": int(grp["succeeded"].fillna(False).sum()),
            "success_rate": float(grp["succeeded"].fillna(False).mean()),
            "dataset": grp["dataset"].dropna().iloc[0] if "dataset" in grp and grp["dataset"].dropna().size else None,
            "attack": grp["attack"].dropna().iloc[0] if "attack" in grp and grp["attack"].dropna().size else None,
            "defense": grp["defense"].dropna().iloc[0] if "defense" in grp and grp["defense"].dropna().size else None,
        }
        for c in numeric_cols:
            row[f"{c}_mean"] = grp[c].mean()
            row[f"{c}_std"] = grp[c].std(ddof=0)
        rows.append(row)

    out = pd.DataFrame(rows)
    if len(out) == 0:
        return out
    out = apply_constraints_and_score(out, stage)
    out = out.sort_values(["feasible", "score"], ascending=[False, False]).reset_index(drop=True)
    out["rank"] = range(1, len(out) + 1)
    return out


def top_k_df(trial_df: pd.DataFrame, stage: dict) -> pd.DataFrame:
    if len(trial_df) == 0:
        return trial_df
    top_k = int(stage.get("top_k", 5))
    feasible_df = trial_df[trial_df["feasible"]].copy() if "feasible" in trial_df.columns else pd.DataFrame()
    if len(feasible_df) == 0:
        return trial_df.head(min(top_k, len(trial_df))).copy()
    return feasible_df.head(min(top_k, len(feasible_df))).copy()


def write_stage_outputs(stage_dir: Path, run_df: pd.DataFrame, trial_df: pd.DataFrame, top_df: pd.DataFrame):
    ensure_dir(stage_dir)
    run_df.to_csv(stage_dir / "stage_runs.csv", index=False)
    trial_df.to_csv(stage_dir / "stage_trials_ranked.csv", index=False)
    feasible_df = trial_df[trial_df["feasible"]].copy() if (len(trial_df) and "feasible" in trial_df.columns) else pd.DataFrame()
    feasible_df.to_csv(stage_dir / "stage_trials_feasible.csv", index=False)
    top_df.to_csv(stage_dir / "stage_trials_topk.csv", index=False)


def export_best_config(output_root: Path, best_row: pd.Series):
    overrides = json.loads(best_row["overrides_json"])
    base_config = best_row["base_config"]
    save_yaml(output_root / "final_best_overrides.yaml", {
        "trial_id": best_row["trial_id"],
        "stage": best_row["stage"],
        "base_config": base_config,
        "score": float(best_row["score"]),
        "feasible": bool(best_row["feasible"]),
        "overrides": overrides,
    })
    save_yaml(output_root / "final_best_resolved_config.yaml", load_final_cfg(base_config, overrides))


def build_final_report(spec: dict, contexts: dict[str, StageContext], all_trials: pd.DataFrame, output_root: Path):
    lines = [
        f"# Auto tune report: {Path(spec['__spec_path__']).stem}",
        "",
        f"- Spec: `{spec['__spec_path__']}`",
        f"- Output root: `{output_root}`",
        f"- Total stages: {len(contexts)}",
        f"- Total ranked trials: {0 if all_trials is None else len(all_trials)}",
        "",
    ]

    for stage_name, ctx in contexts.items():
        lines.extend([
            f"## {stage_name}",
            f"- Stage dir: `{ctx.stage_dir}`",
            f"- Trial count: {len(ctx.trials_df)}",
            f"- Feasible count: {len(ctx.feasible_df)}",
        ])
        if len(ctx.top_df) > 0:
            best = ctx.top_df.iloc[0]
            lines.append(f"- Best trial: `{best['trial_id']}`")
            lines.append(f"- Best score: {best['score']}")
            lines.append(f"- Constraints status: {'pass' if bool(best['feasible']) else 'fail'}")
        lines.append("")

    if all_trials is not None and len(all_trials) > 0:
        feasible_all = all_trials[all_trials["feasible"]] if "feasible" in all_trials.columns else pd.DataFrame()
        best_row = feasible_all.iloc[0] if len(feasible_all) > 0 else all_trials.iloc[0]
        export_best_config(output_root, best_row)
        overrides = json.loads(best_row["overrides_json"])
        lines.extend([
            "## Final recommended trial",
            f"- Trial id: `{best_row['trial_id']}`",
            f"- Stage: `{best_row['stage']}`",
            f"- Base config: `{best_row['base_config']}`",
            f"- Score: {best_row['score']}",
            f"- Feasible: {best_row['feasible']}",
            "",
            "### Overrides",
            "```yaml",
            yaml.safe_dump(overrides, sort_keys=False, allow_unicode=True).rstrip(),
            "```",
            "",
            "### Key metrics (aggregated means)",
        ])
        for key in [
            "final_clean_accuracy_mean", "final_robust_accuracy_mean", "final_backdoor_asr_mean",
            "final_trust_gap_mean", "final_effective_malicious_weight_mean", "avg_extra_server_time_ms_mean",
            "success_rate",
        ]:
            if key in best_row.index and not pd.isna(best_row[key]):
                lines.append(f"- {key}: {best_row[key]}")
        lines.extend([
            "",
            "Generated files:",
            f"- `{output_root / 'all_trials_ranked.csv'}`",
            f"- `{output_root / 'final_best_overrides.yaml'}`",
            f"- `{output_root / 'final_best_resolved_config.yaml'}`",
        ])
    else:
        lines.append("No ranked trials were produced.")

    report_path = output_root / "final_report.md"
    ensure_dir(report_path.parent)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_stage(stage: dict, contexts: dict[str, StageContext], spec: dict, output_root: Path, cli_max_workers: int, cli_force_device: str, dry_run: bool):
    stage_dir = output_root / stage["name"]
    ensure_dir(stage_dir)
    spec_seed = int(spec.get("random_seed", 42))
    max_workers = int(cli_max_workers or stage.get("max_workers") or spec.get("global", {}).get("max_workers", 1) or 1)
    force_device = cli_force_device or stage.get("force_device") or spec.get("global", {}).get("force_device", "")

    trial_rows = build_stage_trials(stage, contexts, spec_seed)
    save_jsonl(stage_dir / "planned_trials.jsonl", [{k: v for k, v in x.items() if k != "overrides"} | {"overrides": x["overrides"]} for x in trial_rows])
    run_plan = build_run_plan_for_stage(stage, trial_rows, force_device)
    save_jsonl(stage_dir / "planned_runs.jsonl", run_plan)

    registry_path = stage_dir / "run_registry.jsonl"
    if registry_path.exists():
        registry_path.unlink()
    run_records = run_stage_plan(run_plan, max_workers, dry_run, registry_path)
    run_df = enrich_run_records_with_metrics(run_records, dry_run)
    trial_df = aggregate_stage_trials(run_df, stage)
    feasible_df = trial_df[trial_df["feasible"]].copy() if (len(trial_df) and "feasible" in trial_df.columns) else pd.DataFrame()
    top_df = top_k_df(trial_df, stage)
    write_stage_outputs(stage_dir, run_df, trial_df, top_df)
    return StageContext(stage["name"], stage_dir, trial_df, top_df, feasible_df, run_df)


def merge_stage_score_and_constraints(stage: dict, global_cfg: dict) -> dict:
    merged = dict(stage)
    merged["constraints"] = [*(global_cfg.get("constraints") or []), *(stage.get("constraints") or [])]
    merged["score"] = {"terms": [*(((global_cfg.get("score") or {}).get("terms")) or []), *(((stage.get("score") or {}).get("terms")) or [])]}
    return merged


def main():
    args = parse_args()
    spec = load_yaml(args.spec)
    spec["__spec_path__"] = args.spec
    output_root = PROJECT_ROOT / spec.get("output_root", f"outputs/tuning/{Path(args.spec).stem}")
    ensure_dir(output_root)
    save_yaml(output_root / "used_spec.yaml", spec)

    contexts: dict[str, StageContext] = {}
    global_cfg = spec.get("global", {}) or {}

    for raw_stage in spec.get("stages", []):
        stage = merge_stage_score_and_constraints(raw_stage, global_cfg)
        ctx = run_stage(stage, contexts, spec, output_root, args.max_workers, args.force_device, args.dry_run)
        contexts[stage["name"]] = ctx
        print(f"[DONE] stage={stage['name']} trials={len(ctx.trials_df)} feasible={len(ctx.feasible_df)}")
        if len(ctx.feasible_df) == 0 and len(ctx.trials_df) > 0 and "feasibility_reason" in ctx.trials_df.columns:
            reasons = (
                ctx.trials_df["feasibility_reason"]
                .fillna("")
                .astype(str)
                .str.split(";")
                .explode()
            )
            reasons = reasons[reasons.str.len() > 0]
            if len(reasons) > 0:
                top_reasons = reasons.value_counts().head(5)
                print("[WARN] no feasible trials. Top rejection reasons:")
                for reason, count in top_reasons.items():
                    print(f"       - {reason}: {count}")

    all_parts = []
    ordered_stage_names = list(contexts.keys())
    for stage_name, ctx in contexts.items():
        if len(ctx.trials_df) == 0:
            continue
        df = ctx.trials_df.copy()
        df["stage_order"] = ordered_stage_names.index(stage_name)
        all_parts.append(df)
    all_trials_df = pd.concat(all_parts, ignore_index=True) if all_parts else pd.DataFrame()
    if len(all_trials_df):
        all_trials_df = all_trials_df.sort_values(["feasible", "score", "stage_order", "rank"], ascending=[False, False, True, True])
    all_trials_df.to_csv(output_root / "all_trials_ranked.csv", index=False)
    build_final_report(spec, contexts, all_trials_df, output_root)
    print(f"[DONE] auto tuning finished. Report: {output_root / 'final_report.md'}")


if __name__ == "__main__":
    main()
