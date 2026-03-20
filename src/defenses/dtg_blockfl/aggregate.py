"""Aggregation helpers for DTG-BlockFL."""

import numpy as np
import copy
import torch


def compute_weights(trust, prob, tau=0.6, eps=1e-8, use_hard_filter: bool = True):
    if use_hard_filter:
        survivor = (prob <= tau).astype(np.float32)
    else:
        survivor = np.ones_like(prob, dtype=np.float32)
    raw = survivor * trust * np.exp(-np.clip(prob, 0, 10))
    raw_sum = raw.sum() + eps
    return raw / raw_sum, survivor


def aggregate_updates(global_model, reports, weights):
    new_state = copy.deepcopy(global_model.state_dict())
    agg = {}
    for k, v in new_state.items():
        tensor = v.detach().cpu()
        if tensor.is_floating_point() or tensor.is_complex():
            agg[k] = torch.zeros_like(tensor)
        else:
            agg[k] = None

    for w, r in zip(weights, reports):
        for k in new_state:
            if agg[k] is None:
                continue
            agg[k] += r['update'][k].detach().cpu().to(dtype=agg[k].dtype) * float(w)

    for k in new_state:
        base = new_state[k].detach().cpu()
        if agg[k] is None:
            new_state[k] = base
        else:
            new_state[k] = base + agg[k]
    global_model.load_state_dict(new_state)
    return global_model
