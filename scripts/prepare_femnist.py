"""Prepare a FEMNIST cache from LEAF-style JSON files.

Expected input structure:
    data/raw/femnist/train/*.json
    data/raw/femnist/test/*.json

Each JSON file should follow LEAF conventions and contain fields such as:
    users, user_data, num_samples

The script writes a single cache file:
    data/processed/femnist_cache.pt
"""

from pathlib import Path
import json
import torch

ROOT = Path('data/raw/femnist')
OUT = Path('data/processed/femnist_cache.pt')


def load_split(split_dir: Path):
    users = []
    user_data = {}
    for fp in sorted(split_dir.glob('*.json')):
        with open(fp, 'r', encoding='utf-8') as f:
            obj = json.load(f)
        users.extend(obj.get('users', []))
        user_data.update(obj.get('user_data', {}))
    return users, user_data


def main():
    train_dir = ROOT / 'train'
    test_dir = ROOT / 'test'
    if not train_dir.exists() or not test_dir.exists():
        raise FileNotFoundError('Expected data/raw/femnist/train and data/raw/femnist/test to exist.')

    train_users, train_data = load_split(train_dir)
    test_users, test_data = load_split(test_dir)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            'train_users': train_users,
            'train_data': train_data,
            'test_users': test_users,
            'test_data': test_data,
        },
        OUT,
    )
    print(f'Saved FEMNIST cache to {OUT}')


if __name__ == '__main__':
    main()
