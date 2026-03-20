"""Adaptive layer-wise stealth backdoor attack.

The goal is to keep the backdoor behavior while avoiding obvious outlier norms.
This implementation captures layer-wise alignment regularization in a compact in-repository form by
mixing the poisoned update with the running malicious direction and clipping the
resulting norm to a configurable multiple of the reference norm.
"""

from __future__ import annotations

import torch
from src.attacks.backdoor import BackdoorAttack


def _update_norm(update) -> float:
    total = 0.0
    for v in update.values():
        total += float(torch.sum(v.float() ** 2).item())
    return total ** 0.5


class StealthBackdoorAttack(BackdoorAttack):
    def __init__(
        self,
        target_label: int = 0,
        trigger_size: int = 3,
        poison_fraction: float = 0.3,
        alignment_penalty: float = 0.05,
        norm_cap_multiplier: float = 1.5,
    ):
        super().__init__(target_label=target_label, trigger_size=trigger_size, poison_fraction=poison_fraction)
        self.alignment_penalty = float(alignment_penalty)
        self.norm_cap_multiplier = float(norm_cap_multiplier)
        self.prev_direction = None

    def poison_update(self, update):
        out = {k: v.clone() for k, v in update.items()}
        current_norm = _update_norm(out)

        if self.prev_direction is not None:
            for k in out:
                if out[k].is_floating_point() or out[k].is_complex():
                    out[k] = (1.0 - self.alignment_penalty) * out[k] + self.alignment_penalty * self.prev_direction[k].to(out[k].dtype)

        mixed_norm = _update_norm(out)
        cap = max(self.norm_cap_multiplier * max(current_norm, 1e-8), 1e-8)
        if mixed_norm > cap:
            scale = cap / max(mixed_norm, 1e-8)
            out = {k: (v * scale if (v.is_floating_point() or v.is_complex()) else v.clone()) for k, v in out.items()}

        self.prev_direction = {
            k: (v.detach().clone().float() if (v.is_floating_point() or v.is_complex()) else torch.zeros_like(v, dtype=torch.float32))
            for k, v in out.items()
        }
        return out
