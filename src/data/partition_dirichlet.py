"""Dirichlet non-IID partitioning for federated learning."""

import numpy as np


def _rebalance_min_size(client_indices, min_size: int, rng):
    """Move samples from larger clients so every client has at least ``min_size`` samples.

    This avoids zero-length local datasets, which would otherwise break the DataLoader
    when ``shuffle=True``. The routine is intentionally lightweight because the starter
    project prioritizes runnability over exact partition fidelity.
    """
    if min_size <= 0:
        return client_indices

    sizes = [len(x) for x in client_indices]
    needers = [i for i, s in enumerate(sizes) if s < min_size]
    if not needers:
        return client_indices

    for dst in needers:
        while len(client_indices[dst]) < min_size:
            donors = [i for i, arr in enumerate(client_indices) if len(arr) > min_size]
            if not donors:
                donors = [i for i, arr in enumerate(client_indices) if len(arr) > 1]
            if not donors:
                break
            donor = max(donors, key=lambda i: len(client_indices[i]))
            take_idx = int(rng.integers(0, len(client_indices[donor])))
            value = client_indices[donor][take_idx]
            client_indices[donor] = np.delete(client_indices[donor], take_idx)
            client_indices[dst] = np.append(client_indices[dst], value)
    return client_indices


def dirichlet_partition(labels, num_clients: int, alpha: float, seed: int = 42, min_size: int = 1):
    """Partition sample indices across clients using class-wise Dirichlet sampling.

    This is a common way to simulate non-IID client data in FL papers. The helper also
    performs a light rebalance step so every client gets at least ``min_size`` samples,
    which makes repeated experiments substantially more stable.
    """
    rng = np.random.default_rng(seed)
    labels = np.asarray(labels)
    unique_classes = np.unique(labels)
    client_indices = [[] for _ in range(num_clients)]

    for cls in unique_classes:
        idx = np.where(labels == cls)[0]
        rng.shuffle(idx)
        proportions = rng.dirichlet([alpha] * num_clients)
        split_points = (np.cumsum(proportions) * len(idx)).astype(int)[:-1]
        chunks = np.split(idx, split_points)
        for cid, chunk in enumerate(chunks):
            client_indices[cid].extend(chunk.tolist())

    client_indices = [np.asarray(x, dtype=np.int64) for x in client_indices]
    client_indices = _rebalance_min_size(client_indices, min_size=min_size, rng=rng)
    return [np.asarray(x, dtype=np.int64) for x in client_indices]
