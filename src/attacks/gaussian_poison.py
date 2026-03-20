"""A simple model poisoning attack that adds noise and scaling to local updates."""

import torch


class GaussianPoisonAttack:
    def __init__(self, std_scale=0.5, update_scale=2.0):
        self.std_scale = std_scale
        self.update_scale = update_scale

    def poison_batch(self, x, y):
        return x, y

    def poison_update(self, update):
        poisoned = {}
        for k, v in update.items():
            if v.is_floating_point() or v.is_complex():
                noise = torch.randn_like(v) * (float(v.float().std()) + 1e-8) * self.std_scale
                poisoned[k] = self.update_scale * v + noise
            else:
                poisoned[k] = v.clone()
        return poisoned
