"""Evaluation metrics used in the DTG-BlockFL research framework.

The functions in this module are designed to remain dependency-safe and easy to audit.
Where scikit-learn is available (it is included in requirements), we use it for
ranking metrics. The helpers return plain Python floats so they can be logged to
JSONL without further conversion.
"""

from __future__ import annotations

from typing import Iterable, Sequence
import numpy as np
import torch
from sklearn.metrics import roc_auc_score, average_precision_score, roc_curve


def accuracy_from_logits(logits: torch.Tensor, labels: torch.Tensor) -> float:
    preds = logits.argmax(dim=1)
    return (preds == labels).float().mean().item()


def average(values: Iterable[float]) -> float:
    values = list(values)
    if len(values) == 0:
        return 0.0
    return float(np.mean(values))


def safe_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return float(default)


def safe_auroc(y_true: Sequence[int], y_score: Sequence[float]) -> float:
    y_true = np.asarray(y_true, dtype=np.int64)
    y_score = np.asarray(y_score, dtype=np.float64)
    if len(np.unique(y_true)) < 2:
        return float('nan')
    return float(roc_auc_score(y_true, y_score))


def safe_auprc(y_true: Sequence[int], y_score: Sequence[float]) -> float:
    y_true = np.asarray(y_true, dtype=np.int64)
    y_score = np.asarray(y_score, dtype=np.float64)
    if len(np.unique(y_true)) < 2:
        return float('nan')
    return float(average_precision_score(y_true, y_score))


def tpr_at_fpr(y_true: Sequence[int], y_score: Sequence[float], target_fpr: float = 0.05) -> float:
    y_true = np.asarray(y_true, dtype=np.int64)
    y_score = np.asarray(y_score, dtype=np.float64)
    if len(np.unique(y_true)) < 2:
        return float('nan')
    fpr, tpr, _ = roc_curve(y_true, y_score)
    valid = np.where(fpr <= target_fpr)[0]
    if len(valid) == 0:
        return 0.0
    return float(tpr[valid[-1]])


def expected_calibration_error_binary(
    y_true: Sequence[int],
    y_prob: Sequence[float],
    n_bins: int = 10,
) -> float:
    """Compute ECE for binary malicious-probability estimates.

    The implementation follows the standard fixed-bin formulation.
    """
    y_true = np.asarray(y_true, dtype=np.float64)
    y_prob = np.asarray(y_prob, dtype=np.float64)
    if y_true.size == 0:
        return 0.0
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        left, right = bins[i], bins[i + 1]
        if i == n_bins - 1:
            mask = (y_prob >= left) & (y_prob <= right)
        else:
            mask = (y_prob >= left) & (y_prob < right)
        if not np.any(mask):
            continue
        conf = float(np.mean(y_prob[mask]))
        acc = float(np.mean(y_true[mask]))
        frac = float(np.mean(mask.astype(np.float64)))
        ece += abs(acc - conf) * frac
    return float(ece)
