"""Generate submission-oriented manifests for the DTG-BlockFL paper workflow."""

from __future__ import annotations

from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_DIR = ROOT / 'manifests'

DATASET_CONFIGS = {
    'mnist': 'configs/mnist_labelflip.yaml',
    'fashion_mnist': 'configs/fashion_labelflip.yaml',
    'cifar10': 'configs/cifar10_backdoor.yaml',
    'femnist': 'configs/femnist_labelflip.yaml',
    'cifar100': 'configs/cifar100_backdoor.yaml',
}

ATTACK_OVERRIDES = {
    'label_flip': {
        'attack.name': 'label_flip',
        'eval.backdoor': False,
    },
    'gaussian_poison': {
        'attack.name': 'gaussian_poison',
        'eval.backdoor': False,
    },
    'model_replacement': {
        'attack.name': 'model_replacement',
        'eval.backdoor': False,
    },
    'backdoor': {
        'attack.name': 'backdoor',
        'eval.backdoor': True,
    },
    'stealth_backdoor': {
        'attack.name': 'stealth_backdoor',
        'eval.backdoor': True,
    },
    'slow_drift': {
        'attack.name': 'slow_drift',
        'eval.backdoor': False,
    },
}

MAIN_BASELINES = [
    'fedavg', 'krum', 'median', 'trimmed_mean', 'rfa',
    'fltrust', 'fldetector', 'contra', 'flest', 'd_byz_sgdm', 'dtg_blockfl'
]

STRICT_BACKDOOR_BASELINES = ['fldetector', 'alignins', 'mars', 'dtg_blockfl']

ABLATIONS = [
    ('full', {}),
    ('w_o_detection', {'defense.params.use_detection': False}),
    ('w_o_graph', {'defense.params.use_graph': False}),
    ('w_o_history', {'defense.params.use_history': False}),
    ('w_o_hard_filter', {'defense.params.use_hard_filter': False}),
    ('w_o_blockchain', {'audit.enabled': False}),
]


def dump_yaml(path: Path, obj: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        yaml.safe_dump(obj, f, sort_keys=False, allow_unicode=True)


def build_full_manifest():
    experiments = []
    for dataset, base_config in DATASET_CONFIGS.items():
        for attack_name, attack_overrides in ATTACK_OVERRIDES.items():
            for defense in MAIN_BASELINES:
                overrides = dict(attack_overrides)
                overrides['defense.name'] = defense
                if dataset == 'femnist':
                    overrides.setdefault('dataset.femnist.min_samples_per_user', 1)
                if defense == 'fltrust':
                    overrides.setdefault('defense.params.use_server_reference', True)
                    overrides.setdefault('defense.params.server_root_size', 128)
                experiments.append({
                    'name': f'{dataset}_{attack_name}_{defense}',
                    'base_config': base_config,
                    'overrides': overrides,
                })
    return {
        'base_config': 'configs/mnist_labelflip.yaml',
        'seeds': [41, 42, 43, 44, 45],
        'common_overrides': {
            'checkpoint.enabled': True,
            'checkpoint.every_rounds': 25,
        },
        'experiments': experiments,
    }


def build_strict_backdoor_manifest():
    experiments = []
    for dataset, base_config in [('cifar10', 'configs/cifar10_stealth_backdoor.yaml'), ('cifar100', 'configs/cifar100_backdoor.yaml')]:
        for defense in STRICT_BACKDOOR_BASELINES:
            overrides = {
                'attack.name': 'stealth_backdoor' if dataset == 'cifar10' else 'backdoor',
                'defense.name': defense,
                'eval.backdoor': True,
            }
            experiments.append({
                'name': f'{dataset}_strict_{defense}',
                'base_config': base_config,
                'overrides': overrides,
            })
    return {
        'base_config': 'configs/cifar10_stealth_backdoor.yaml',
        'seeds': [41, 42, 43, 44, 45],
        'common_overrides': {
            'checkpoint.enabled': True,
            'checkpoint.every_rounds': 25,
        },
        'experiments': experiments,
    }


def build_ablation_manifest():
    experiments = []
    for name, overrides in ABLATIONS:
        experiments.append({
            'name': name,
            'base_config': 'configs/dtg_ablation.yaml',
            'overrides': overrides,
        })
    return {
        'base_config': 'configs/dtg_ablation.yaml',
        'seeds': [41, 42, 43, 44, 45],
        'common_overrides': {
            'checkpoint.enabled': True,
            'checkpoint.every_rounds': 20,
        },
        'experiments': experiments,
    }


def build_accountability_manifest():
    return {
        'base_config': 'configs/cifar10_stealth_backdoor.yaml',
        'seeds': [41, 42, 43, 44, 45],
        'common_overrides': {
            'checkpoint.enabled': True,
            'checkpoint.every_rounds': 20,
        },
        'experiments': [
            {
                'name': 'dtg_with_audit',
                'overrides': {
                    'defense.name': 'dtg_blockfl',
                    'audit.enabled': True,
                    'attack.name': 'stealth_backdoor',
                    'eval.backdoor': True,
                },
            },
            {
                'name': 'dtg_without_audit',
                'overrides': {
                    'defense.name': 'dtg_blockfl',
                    'audit.enabled': False,
                    'attack.name': 'stealth_backdoor',
                    'eval.backdoor': True,
                },
            },
        ],
    }


def main():
    dump_yaml(MANIFEST_DIR / 'paper_full_v13.yaml', build_full_manifest())
    dump_yaml(MANIFEST_DIR / 'paper_strict_backdoor_v13.yaml', build_strict_backdoor_manifest())
    dump_yaml(MANIFEST_DIR / 'paper_ablation_v13.yaml', build_ablation_manifest())
    dump_yaml(MANIFEST_DIR / 'paper_accountability_v13.yaml', build_accountability_manifest())
    print('Generated manifests: paper_full_v13.yaml, paper_strict_backdoor_v13.yaml, paper_ablation_v13.yaml, paper_accountability_v13.yaml')


if __name__ == '__main__':
    main()
