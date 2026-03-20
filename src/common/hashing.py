"""Hashing helpers used by pseudo blockchain logging."""

import hashlib


def hash_update(update: dict) -> str:
    h = hashlib.sha256()
    for key in sorted(update.keys()):
        h.update(update[key].cpu().numpy().tobytes())
    return h.hexdigest()
