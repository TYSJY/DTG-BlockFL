"""Model replacement attack.

This implementation scales the malicious local update to
amplify its influence on the server aggregation.
"""

from __future__ import annotations


class ModelReplacementAttack:
    def __init__(self, replacement_scale: float = 8.0):
        self.replacement_scale = float(replacement_scale)

    def poison_batch(self, x, y):
        return x, y

    def poison_update(self, update):
        out = {}
        for k, v in update.items():
            if v.is_floating_point() or v.is_complex():
                out[k] = v * self.replacement_scale
            else:
                out[k] = v.clone()
        return out
