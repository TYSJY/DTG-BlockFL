"""Simple corner-trigger backdoor attack.

This implementation is intentionally compact and suitable for unified in-repository experimentation.
"""

import torch


class BackdoorAttack:
    def __init__(self, target_label=0, trigger_size=3, poison_fraction=0.3):
        self.target_label = target_label
        self.trigger_size = trigger_size
        self.poison_fraction = poison_fraction

    def poison_batch(self, x, y):
        batch_size = x.size(0)
        num_poison = max(1, int(batch_size * self.poison_fraction))
        x = x.clone()
        y = y.clone()

        # Apply a white square trigger to the bottom-right corner.
        x[:num_poison, :, -self.trigger_size:, -self.trigger_size:] = 1.0
        y[:num_poison] = self.target_label
        return x, y

    def poison_update(self, update):
        return update
