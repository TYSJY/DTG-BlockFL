"""Feature extraction for DTG-BlockFL.

The feature vector now tracks the paper-facing four core cues plus an explicit
history term ``h_i^(t)``:

1. update norm
2. distance to trusted centroid
3. cosine dissimilarity to trusted centroid
4. local loss variation
5. temporal fluctuation ``h_i^(t)`` against the client's recent update history
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

import numpy as np
import torch


FEATURE_NAMES = [
    'update_norm',
    'centroid_distance',
    'cosine_dissimilarity',
    'loss_delta',
    'temporal_fluctuation',
]


def flatten_update(update):
    parts = []
    for tensor in update.values():
        if tensor.is_floating_point() or tensor.is_complex():
            parts.append(tensor.reshape(-1).float())
    if not parts:
        return torch.zeros(1, dtype=torch.float32)
    return torch.cat(parts, dim=0)


def _temporal_reference(history_vectors: Optional[Dict[int, List[torch.Tensor]]], cid: int) -> Optional[torch.Tensor]:
    if history_vectors is None:
        return None
    hist = history_vectors.get(cid, [])
    if not hist:
        return None
    stacked = torch.stack([v.float() for v in hist], dim=0)
    return torch.mean(stacked, dim=0)


def compute_features(reports, trusted_centroid=None, prev_losses=None, history_vectors=None, eps: float = 1e-8):
    vectors = []
    features = []
    feature_details = []

    for report in reports:
        vec = flatten_update(report['update']).float()
        vectors.append(vec)

    if trusted_centroid is None:
        trusted_centroid = torch.mean(torch.stack(vectors), dim=0)
    else:
        trusted_centroid = trusted_centroid.float()

    centroid_norm = float(torch.norm(trusted_centroid).item())

    for report, vec in zip(reports, vectors):
        norm = float(torch.norm(vec, p=2).item())
        dist = float(torch.norm(vec - trusted_centroid, p=2).item())

        denom = (torch.norm(vec) * torch.norm(trusted_centroid)).item() + eps
        cosine = float(torch.dot(vec, trusted_centroid).item() / denom)
        cosine_dissim = 1.0 - cosine

        previous = prev_losses.get(report['cid'], report['loss']) if prev_losses is not None else report['loss']
        loss_delta = float(abs(report['loss'] - previous))

        history_ref = _temporal_reference(history_vectors, report['cid'])
        if history_ref is None:
            temporal_fluct = 0.0
        else:
            hist_norm = float(torch.norm(history_ref).item())
            fluct = torch.norm(vec - history_ref, p=2).item()
            temporal_fluct = float(fluct / (hist_norm + centroid_norm + eps))

        row = [norm, dist, cosine_dissim, loss_delta, temporal_fluct]
        features.append(row)
        feature_details.append({name: float(value) for name, value in zip(FEATURE_NAMES, row)})

    return np.asarray(features, dtype=np.float32), vectors, feature_details
