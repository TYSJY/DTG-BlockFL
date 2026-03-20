"""Utilities for FEMNIST client partitions from LEAF-style cached data."""

from pathlib import Path
import torch
from torch.utils.data import Dataset


class FEMNISTUserDataset(Dataset):
    """Dataset wrapper for one FEMNIST user.

    The cache file is expected to be created by scripts/prepare_femnist.py.
    Each user entry should contain keys `x` and `y`.
    """

    def __init__(self, x_list, y_list):
        self.x = torch.tensor(x_list, dtype=torch.float32).view(-1, 1, 28, 28)
        if self.x.max() > 1.0:
            self.x = self.x / 255.0
        self.y = torch.tensor(y_list, dtype=torch.long)

    def __len__(self):
        return len(self.y)

    def __getitem__(self, idx):
        return self.x[idx], self.y[idx]


class FEMNISTCombinedDataset(Dataset):
    def __init__(self, xs, ys):
        self.x = torch.tensor(xs, dtype=torch.float32).view(-1, 1, 28, 28)
        if self.x.max() > 1.0:
            self.x = self.x / 255.0
        self.y = torch.tensor(ys, dtype=torch.long)

    def __len__(self):
        return len(self.y)

    def __getitem__(self, idx):
        return self.x[idx], self.y[idx]


def load_femnist_cache(cache_path='data/processed/femnist_cache.pt'):
    path = Path(cache_path)
    if not path.exists():
        raise FileNotFoundError(
            'FEMNIST cache not found. Put LEAF json files under data/raw/femnist and run scripts/prepare_femnist.py first.'
        )
    return torch.load(path, map_location='cpu')
