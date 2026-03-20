"""Utilities to convert a centralized dataset into client subsets."""

import random
from torch.utils.data import Subset
from src.data.datasets import build_datasets
from src.data.partition_dirichlet import dirichlet_partition
from src.data.partition_femnist import FEMNISTUserDataset


def _select_femnist_users(cache, cfg):
    femnist_cfg = cfg.get('dataset', {}).get('femnist', {})
    policy = femnist_cfg.get('user_sampling', 'first_n')
    min_samples = int(femnist_cfg.get('min_samples_per_user', 1))
    requested = int(cfg['federated']['num_clients'])

    candidates = []
    for user in cache['train_users']:
        num_samples = len(cache['train_data'][user]['y'])
        if num_samples >= min_samples:
            candidates.append(user)

    if len(candidates) < requested:
        raise RuntimeError(
            f'Not enough FEMNIST users after filtering: need {requested}, found {len(candidates)}.'
        )

    if policy == 'first_n':
        users = candidates[:requested]
    elif policy == 'random_n':
        rng = random.Random(int(cfg.get('seed', 42)))
        users = sorted(rng.sample(candidates, requested))
    elif policy == 'fixed_list':
        fixed = femnist_cfg.get('fixed_users', [])
        users = [u for u in fixed if u in candidates]
        if len(users) < requested:
            raise RuntimeError('Not enough valid users in dataset.femnist.fixed_users.')
        users = users[:requested]
    else:
        raise ValueError(f'Unsupported FEMNIST user_sampling policy: {policy}')
    return users


def build_federated_datasets(cfg):
    dataset_name = cfg['dataset']['name'].lower()
    train_set, test_set = build_datasets(cfg['dataset']['name'], cfg['dataset']['root'])

    if dataset_name == 'femnist':
        cache = train_set
        client_sets = []
        users = _select_femnist_users(cache, cfg)
        for user in users:
            obj = cache['train_data'][user]
            client_sets.append(FEMNISTUserDataset(obj['x'], obj['y']))
        return client_sets, test_set

    labels = getattr(train_set, 'targets', None)
    if labels is None:
        labels = getattr(train_set, 'labels', None)
    if labels is None:
        raise RuntimeError('Could not find labels/targets in dataset object.')

    min_samples_per_client = int(cfg.get('partition', {}).get('min_samples_per_client', 1))
    client_indices = dirichlet_partition(
        labels=labels,
        num_clients=cfg['federated']['num_clients'],
        alpha=cfg['partition']['alpha'],
        seed=cfg['seed'],
        min_size=min_samples_per_client,
    )

    client_sets = [Subset(train_set, idx) for idx in client_indices]
    return client_sets, test_set
