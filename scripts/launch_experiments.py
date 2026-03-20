"""Batch launcher for multi-seed and multi-config experiments.

Manifest example:
  base_config: configs/mnist_labelflip.yaml
  seeds: [1, 2, 3]
  common_overrides:
    federated.rounds: 10
  experiments:
    - name: dtg
      overrides:
        defense.name: dtg_blockfl
    - name: cifar_backdoor
      base_config: configs/cifar10_backdoor.yaml
      overrides:
        defense.name: dtg_blockfl
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import itertools
import json
from pathlib import Path
import subprocess
import sys
import time
import os
import yaml


def load_yaml(path: str):
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def dict_to_override_list(d: dict | None):
    items = []
    for k, v in (d or {}).items():
        if isinstance(v, (dict, list)):
            items.append(f"{k}={json.dumps(v)}")
        else:
            items.append(f"{k}={v}")
    return items


def expand_grid(grid: dict | None):
    if not grid:
        return [({}, 'base')]
    keys = list(grid.keys())
    values = [grid[k] for k in keys]
    combos = []
    for combo in itertools.product(*values):
        current = dict(zip(keys, combo))
        tag = '_'.join(f"{k.split('.')[-1]}{v}" for k, v in current.items())
        combos.append((current, tag))
    return combos


def build_plan(manifest: dict):
    default_base_config = manifest['base_config']
    seeds = manifest.get('seeds', [42])
    common = manifest.get('common_overrides', {})
    experiments = manifest.get('experiments', [])
    plan = []
    for exp in experiments:
        exp_name = exp.get('name', 'exp')
        exp_overrides = exp.get('overrides', {})
        exp_base_config = exp.get('base_config', default_base_config)
        for grid_overrides, grid_tag in expand_grid(exp.get('grid')):
            for seed in seeds:
                overrides = {}
                overrides.update(common)
                overrides.update(exp_overrides)
                overrides.update(grid_overrides)
                overrides['seed'] = seed
                forced_device = os.environ.get('DTG_FORCE_DEVICE', '').strip()
                if forced_device:
                    overrides['device'] = forced_device
                tag = f"{exp_name}_{grid_tag}" if grid_tag != 'base' else exp_name
                plan.append({
                    'base_config': exp_base_config,
                    'seed': seed,
                    'tag': tag,
                    'overrides': overrides,
                })
    return plan


def run_one(item: dict, dry_run: bool = False):
    cmd = [sys.executable, 'run.py', '--config', item['base_config'], '--tag', item['tag'], '--set']
    cmd.extend(dict_to_override_list(item['overrides']))
    started = time.time()
    if dry_run:
        return {'cmd': cmd, 'returncode': 0, 'duration_sec': 0.0}
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return {
        'cmd': cmd,
        'returncode': proc.returncode,
        'duration_sec': round(time.time() - started, 3),
        'stdout_tail': '\n'.join(proc.stdout.splitlines()[-10:]),
        'stderr_tail': '\n'.join(proc.stderr.splitlines()[-20:]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest', required=True)
    parser.add_argument('--max_workers', type=int, default=1)
    parser.add_argument('--dry_run', action='store_true')
    parser.add_argument('--registry_out', default='outputs/registry/batch_runs.jsonl')
    args = parser.parse_args()

    manifest = load_yaml(args.manifest)
    plan = build_plan(manifest)
    print(f"Built plan with {len(plan)} runs from {args.manifest}")

    registry_out = Path(args.registry_out)
    registry_out.parent.mkdir(parents=True, exist_ok=True)

    def write_record(record):
        with open(registry_out, 'a', encoding='utf-8') as f:
            f.write(json.dumps(record, ensure_ascii=False) + '\n')

    if args.max_workers <= 1:
        for item in plan:
            result = run_one(item, dry_run=args.dry_run)
            record = {**item, **result}
            write_record(record)
            print(record['returncode'], ' '.join(result['cmd']))
    else:
        with ThreadPoolExecutor(max_workers=args.max_workers) as ex:
            fut_map = {ex.submit(run_one, item, args.dry_run): item for item in plan}
            for fut in as_completed(fut_map):
                item = fut_map[fut]
                result = fut.result()
                record = {**item, **result}
                write_record(record)
                print(record['returncode'], ' '.join(result['cmd']))

    print(f"Saved registry to {registry_out}")


if __name__ == '__main__':
    main()
