"""Main entrypoint for DTG-BlockFL reproduction starter.

Examples:
    python run.py --config configs/mnist_labelflip.yaml
    python run.py --config configs/mnist_labelflip.yaml --set seed=2 defense.name=fedavg
    python run.py --config configs/mnist_labelflip.yaml --resume outputs/ckpts/exp_round10.pt
"""

import argparse
from pathlib import Path
from src.common.utils import load_yaml, ensure_dir, apply_overrides
from src.common.seed import set_seed
from src.fl.server import FLServer


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=str, required=True, help='Path to a YAML config file.')
    parser.add_argument('--set', nargs='*', default=[], help='Override config values with dotted key=value pairs.')
    parser.add_argument('--resume', type=str, default='', help='Optional checkpoint path to resume from.')
    parser.add_argument('--tag', type=str, default='', help='Optional suffix tag appended to experiment_name.')
    return parser.parse_args()


def _defense_alias(defense_name: str) -> str:
    aliases = {
        'dtg_blockfl': 'dtg',
        'fedavg': 'fedavg',
        'median': 'median',
        'trimmed_mean': 'trimmed_mean',
        'krum': 'krum',
        'rfa': 'rfa',
        'fltrust': 'fltrust',
        'fldetector': 'fldetector',
        'contra': 'contra',
        'flest': 'flest',
        'alignins': 'alignins',
        'mars': 'mars',
        'd_byz_sgdm': 'd_byz_sgdm',
    }
    return aliases.get(str(defense_name).lower(), str(defense_name).lower())


def _inject_defense_name(base_name: str, defense_name: str) -> str:
    alias = _defense_alias(defense_name)
    known_aliases = [
        'trimmed_mean', 'd_byz_sgdm', 'fldetector', 'alignins', 'fltrust',
        'fedavg', 'median', 'contra', 'flest', 'krum', 'mars', 'rfa', 'dtg'
    ]
    for known in known_aliases:
        suffix = f'_{known}'
        if base_name.endswith(suffix):
            return f"{base_name[: -len(suffix)]}_{alias}" if known != alias else base_name
    if f'_{alias}_' in base_name or base_name.endswith(f'_{alias}'):
        return base_name
    return f'{base_name}_{alias}'


def build_experiment_name(cfg, config_path: str, tag: str = ''):
    base_name = cfg.get('experiment_name')
    if not base_name:
        base_name = Path(config_path).stem
    defense_name = cfg.get('defense', {}).get('name')
    if defense_name:
        base_name = _inject_defense_name(base_name, defense_name)
    seed = cfg.get('seed', None)
    if seed is not None and f"seed{seed}" not in base_name:
        base_name = f"{base_name}_seed{seed}"
    if tag:
        if not base_name.endswith(f'_{tag}'):
            base_name = f"{base_name}_{tag}"
    return base_name


def main():
    args = parse_args()
    cfg = load_yaml(args.config)
    cfg = apply_overrides(cfg, args.set)
    if args.resume:
        cfg.setdefault('resume', {})
        cfg['resume']['path'] = args.resume
    cfg['experiment_name'] = build_experiment_name(cfg, args.config, args.tag)
    set_seed(cfg.get('seed', 42))

    ensure_dir('outputs/logs')
    ensure_dir('outputs/metrics')
    ensure_dir('outputs/figures')
    ensure_dir('outputs/tensorboard')
    ensure_dir('outputs/registry')

    server = FLServer(cfg)
    server.setup()
    server.train()


if __name__ == '__main__':
    main()
