"""Additional baseline aggregators.

These are compact, transparent implementations intended for reproducible comparisons.
They are not heavily optimized.
"""

import copy
import torch


def _flatten_update(update):
    parts = []
    for v in update.values():
        if v.is_floating_point() or v.is_complex():
            parts.append(v.flatten().float())
    if not parts:
        return torch.zeros(1, dtype=torch.float32)
    return torch.cat(parts, dim=0)


def _unflatten_like(flat, reference_update):
    out = {}
    cursor = 0
    for k, v in reference_update.items():
        if v.is_floating_point() or v.is_complex():
            numel = v.numel()
            out[k] = flat[cursor: cursor + numel].view_as(v).to(dtype=v.dtype)
            cursor += numel
        else:
            out[k] = torch.zeros_like(v)
    return out


def _apply_delta(global_model, delta):
    state = copy.deepcopy(global_model.state_dict())
    for k in state:
        base = state[k].detach().cpu()
        if base.is_floating_point() or base.is_complex():
            state[k] = base + delta[k].detach().cpu().to(dtype=base.dtype)
        else:
            state[k] = base
    global_model.load_state_dict(state)
    return global_model


def median_aggregate(global_model, reports):
    flats = torch.stack([_flatten_update(r['update']) for r in reports], dim=0)
    med = flats.median(dim=0).values
    delta = _unflatten_like(med, reports[0]['update'])
    return _apply_delta(global_model, delta)


def trimmed_mean_aggregate(global_model, reports, trim_ratio=0.2):
    flats = torch.stack([_flatten_update(r['update']) for r in reports], dim=0)
    n = flats.size(0)
    trim_k = int(n * trim_ratio)
    sorted_vals, _ = flats.sort(dim=0)
    kept = sorted_vals[trim_k: n - trim_k] if n - 2 * trim_k > 0 else sorted_vals
    mean = kept.mean(dim=0)
    delta = _unflatten_like(mean, reports[0]['update'])
    return _apply_delta(global_model, delta)


def krum_aggregate(global_model, reports, byzantine_count=None):
    flats = torch.stack([_flatten_update(r['update']) for r in reports], dim=0)
    n = flats.size(0)
    pairwise = torch.cdist(flats, flats, p=2) ** 2
    if byzantine_count is None:
        byzantine_count = max((n - 2) // 2, 0)
    neighbor_count = max(n - byzantine_count - 2, 1)
    scores = []
    for i in range(n):
        vals, _ = torch.sort(pairwise[i])
        scores.append(vals[1: 1 + neighbor_count].sum())
    best = int(torch.argmin(torch.tensor(scores)))
    delta = reports[best]['update']
    return _apply_delta(global_model, delta)


def rfa_aggregate(global_model, reports, iters=3):
    """A geometric-median-style reference implementation."""
    flats = torch.stack([_flatten_update(r['update']) for r in reports], dim=0)
    guess = flats.mean(dim=0)
    for _ in range(iters):
        d = torch.norm(flats - guess.unsqueeze(0), dim=1).clamp_min(1e-6)
        w = 1.0 / d
        guess = (w.unsqueeze(1) * flats).sum(dim=0) / w.sum()
    delta = _unflatten_like(guess, reports[0]['update'])
    return _apply_delta(global_model, delta)
