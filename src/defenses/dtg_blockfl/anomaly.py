"""Anomaly scoring and malicious probability estimation."""

from __future__ import annotations

import numpy as np


def mad(values):
    med = np.median(values)
    return np.median(np.abs(values - med))


def robust_z(values, eps=1e-8):
    med = np.median(values)
    return (values - med) / (mad(values) + eps)


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def _normalize_lambda(lambda_weights, feature_dim: int):
    if lambda_weights is None:
        weights = np.ones(feature_dim, dtype=np.float32)
    else:
        weights = np.asarray(lambda_weights, dtype=np.float32).reshape(-1)
        if weights.size < feature_dim:
            pad = np.full(feature_dim - weights.size, float(np.mean(weights)) if weights.size > 0 else 1.0, dtype=np.float32)
            weights = np.concatenate([weights, pad], axis=0)
        elif weights.size > feature_dim:
            weights = weights[:feature_dim]
    denom = float(np.sum(np.abs(weights)))
    if denom < 1e-8:
        return np.ones(feature_dim, dtype=np.float32) / feature_dim
    return weights / denom


def anomaly_probability(features, lambda_weights=None, kappa=1.0, b=0.0):
    feature_dim = int(features.shape[1])
    lambda_weights = _normalize_lambda(lambda_weights, feature_dim)

    z_columns = [robust_z(features[:, j]) for j in range(feature_dim)]
    z = np.stack(z_columns, axis=1)

    scores = (z * lambda_weights).sum(axis=1)
    scaled_scores = robust_z(scores)
    probs = sigmoid(kappa * scaled_scores + b)
    return scores, probs, z, lambda_weights
