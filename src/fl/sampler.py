"""Client sampling utilities with deterministic round-wise sampling."""

import math
import random


def sample_clients(num_clients: int, participation_rate: float, seed: int = 42, round_id: int = 0):
    """Sample client ids deterministically for a given round.

    This makes repeated runs with the same config and seed exactly reproducible.
    """
    num_selected = max(1, math.ceil(num_clients * participation_rate))
    rng = random.Random(seed + 100003 * round_id)
    return sorted(rng.sample(range(num_clients), num_selected))
