"""Dynamic trust update."""

import numpy as np


def normalize_quality(loss_deltas, eps=1e-8):
    loss_deltas = np.asarray(loss_deltas, dtype=np.float32)
    quality = 1.0 / (1.0 + loss_deltas)
    quality = (quality - quality.min()) / (quality.max() - quality.min() + eps)
    return quality


def update_trust(previous_trust, malicious_prob, graph_score, quality_score,
                 rho=0.80, tau=0.60, eta=0.15, alpha=0.45, beta=0.35, gamma=0.20):
    trust_tilde = (
        rho * previous_trust
        + (1.0 - rho) * (alpha * (1.0 - malicious_prob) + beta * graph_score + gamma * quality_score)
        - eta * (malicious_prob > tau).astype(float)
    )
    return np.clip(trust_tilde, 0.0, 1.0)
