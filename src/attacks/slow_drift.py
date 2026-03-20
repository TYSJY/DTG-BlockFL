"""Slow-drift stealth poisoning.

This attack adds a persistent low-magnitude bias vector whose amplitude grows
with the communication round. It is intended as a compact proxy for the
long-horizon stealth poisoning setting used in the paper.
"""

from __future__ import annotations

import torch


def _flatten_norm(update) -> float:
    total = 0.0
    for v in update.values():
        total += float(torch.sum(v.float() ** 2).item())
    return total ** 0.5


class SlowDriftAttack:
    def __init__(self, start_amp: float = 0.15, end_amp: float = 0.25, total_rounds: int = 100):
        self.start_amp = float(start_amp)
        self.end_amp = float(end_amp)
        self.total_rounds = max(int(total_rounds), 1)
        self.round_id = 1
        self.bias = None

    def poison_batch(self, x, y):
        return x, y

    def set_round(self, round_id: int):
        self.round_id = int(round_id)

    def poison_update(self, update):
        if self.bias is None:
            self.bias = {
                k: (torch.sign(v.float() + 1e-8) if (v.is_floating_point() or v.is_complex()) else torch.zeros_like(v, dtype=torch.float32))
                for k, v in update.items()
            }
        t = min(max((self.round_id - 1) / max(self.total_rounds - 1, 1), 0.0), 1.0)
        amp = self.start_amp + t * (self.end_amp - self.start_amp)
        base_norm = max(_flatten_norm(update), 1e-8)
        bias_norm = max(_flatten_norm(self.bias), 1e-8)
        scale = amp * base_norm / bias_norm
        out = {}
        for k, v in update.items():
            if v.is_floating_point() or v.is_complex():
                out[k] = v + self.bias[k].to(v.dtype) * scale
            else:
                out[k] = v.clone()
        return out
