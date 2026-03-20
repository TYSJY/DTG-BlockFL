"""Dynamic trust graph utilities."""

import numpy as np


def build_topk_graph(features, k=5, eps=1e-8):
    """Build an RBF-similarity graph and keep only top-k neighbors per node."""
    n = features.shape[0]
    d2 = np.sum((features[:, None, :] - features[None, :, :]) ** 2, axis=-1)
    mask = ~np.eye(n, dtype=bool)
    sigma2 = np.median(d2[mask]) + eps
    adjacency = np.exp(-d2 / sigma2)
    np.fill_diagonal(adjacency, 0.0)

    sparse = np.zeros_like(adjacency)
    for i in range(n):
        idx = np.argsort(adjacency[i])[-k:]
        sparse[i, idx] = adjacency[i, idx]
    return sparse


def graph_consistency(adjacency, previous_trust, eps=1e-8):
    return (adjacency @ previous_trust) / (adjacency.sum(axis=1) + eps)
