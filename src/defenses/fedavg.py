"""Standard FedAvg aggregation."""

import copy
import torch


def fedavg_aggregate(global_model, reports):
    new_state = copy.deepcopy(global_model.state_dict())
    total_samples = sum(r['num_samples'] for r in reports)

    agg = {}
    for k, v in new_state.items():
        tensor = v.detach().cpu()
        if tensor.is_floating_point() or tensor.is_complex():
            agg[k] = torch.zeros_like(tensor)
        else:
            agg[k] = None
    for r in reports:
        weight = r['num_samples'] / max(total_samples, 1)
        for k in new_state.keys():
            if agg[k] is None:
                continue
            agg[k] += r['update'][k].detach().cpu().to(dtype=agg[k].dtype) * float(weight)

    for k in new_state.keys():
        base = new_state[k].detach().cpu()
        if agg[k] is None:
            new_state[k] = base
        else:
            new_state[k] = base + agg[k]

    global_model.load_state_dict(new_state)
    return global_model
