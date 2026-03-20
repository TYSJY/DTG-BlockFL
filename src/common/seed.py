"""Utilities for reproducibility."""

import random
import numpy as np
import torch


def set_seed(seed: int = 42) -> None:
    """Set random seeds for Python, NumPy, and PyTorch.

    This is important because federated learning experiments are sensitive to:
    - client sampling
    - Dirichlet data partitioning
    - malicious client selection
    - parameter initialization
    """
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
