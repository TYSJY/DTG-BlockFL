"""Backdoor evaluation helpers.

Earlier revisions approximated robust accuracy as clean_accuracy * (1 - ASR),
which is convenient but too loose for publication-oriented experiments.
This module now provides a stricter triggered evaluation on non-target samples.
"""

from __future__ import annotations

import torch
from torch.utils.data import DataLoader


def _apply_corner_trigger(x: torch.Tensor, trigger_size: int) -> torch.Tensor:
    x = x.clone()
    x[:, :, -trigger_size:, -trigger_size:] = 1.0
    return x


def evaluate_backdoor_metrics(model, dataset, target_label=0, trigger_size=3, batch_size=256, device='cpu'):
    """Evaluate clean-triggered backdoor behavior.

    Returns a dict with:
      - asr_non_target: attack success rate on samples whose ground-truth label is not the target
      - triggered_accuracy_non_target: accuracy on triggered non-target samples w.r.t. the original label
      - triggered_accuracy_all: accuracy on all triggered samples w.r.t. the original label
    """
    model.eval()
    model.to(device)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)

    success_non_target = 0
    total_non_target = 0
    correct_non_target = 0
    correct_all = 0
    total_all = 0

    with torch.no_grad():
        for x, y in loader:
            x = x.to(device)
            y = y.to(device)
            x_trig = _apply_corner_trigger(x, trigger_size)
            logits = model(x_trig)
            preds = logits.argmax(dim=1)

            non_target = (y != int(target_label))
            if non_target.any():
                success_non_target += (preds[non_target] == int(target_label)).sum().item()
                correct_non_target += (preds[non_target] == y[non_target]).sum().item()
                total_non_target += int(non_target.sum().item())

            correct_all += (preds == y).sum().item()
            total_all += x.size(0)

    asr_non_target = success_non_target / max(total_non_target, 1)
    triggered_accuracy_non_target = correct_non_target / max(total_non_target, 1)
    triggered_accuracy_all = correct_all / max(total_all, 1)
    return {
        'asr_non_target': asr_non_target,
        'triggered_accuracy_non_target': triggered_accuracy_non_target,
        'triggered_accuracy_all': triggered_accuracy_all,
    }


def evaluate_backdoor_asr(model, dataset, target_label=0, trigger_size=3, batch_size=256, device='cpu'):
    metrics = evaluate_backdoor_metrics(
        model,
        dataset,
        target_label=target_label,
        trigger_size=trigger_size,
        batch_size=batch_size,
        device=device,
    )
    return metrics['asr_non_target']
