"""Advanced comparison baselines.

This module now mixes two fidelity levels:

- compact reference variants for a few lightweight baselines;
- stronger paper-faithful re-implementations for FLDetector, AlignIns,
  MARS, and delayed-momentum D-Byz-SGDM / DeMoA-style aggregation.

The upgraded baselines are still integrated into this repository's training
loop instead of vendoring the authors' full projects, but their decision rules
and state updates now follow the corresponding papers much more closely than
simple one-shot approximations.
"""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import torch


TensorDict = Dict[str, torch.Tensor]


def _flatten_update(update: TensorDict) -> torch.Tensor:
    parts = []
    for v in update.values():
        if v.is_floating_point() or v.is_complex():
            parts.append(v.flatten().float())
    if not parts:
        return torch.zeros(1, dtype=torch.float32)
    return torch.cat(parts, dim=0)


def _unflatten_like(flat: torch.Tensor, reference_update: TensorDict) -> TensorDict:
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


def _flatten_model_state(model: torch.nn.Module) -> torch.Tensor:
    state = model.state_dict()
    parts = []
    for v in state.values():
        tensor = v.detach().cpu()
        if tensor.is_floating_point() or tensor.is_complex():
            parts.append(tensor.flatten().float())
    if not parts:
        return torch.zeros(1, dtype=torch.float32)
    return torch.cat(parts, dim=0)


def _apply_delta(global_model: torch.nn.Module, delta: TensorDict) -> torch.nn.Module:
    state = copy.deepcopy(global_model.state_dict())
    for k in state:
        base = state[k].detach().cpu()
        if base.is_floating_point() or base.is_complex():
            state[k] = base + delta[k].detach().cpu().to(dtype=base.dtype)
        else:
            state[k] = base
    global_model.load_state_dict(state)
    return global_model


def _mean_update(reports: Sequence[dict], weights: Optional[torch.Tensor] = None) -> torch.Tensor:
    flats = torch.stack([_flatten_update(r['update']).float() for r in reports], dim=0)
    if weights is None:
        weights = torch.ones(flats.size(0), dtype=flats.dtype)
    weights = weights / weights.sum().clamp_min(1e-8)
    return torch.sum(flats * weights.unsqueeze(1), dim=0)


def _cosine(a: torch.Tensor, b: torch.Tensor) -> float:
    denom = torch.norm(a) * torch.norm(b) + 1e-8
    return float(torch.dot(a, b) / denom)


def _as_probability(scores: np.ndarray) -> np.ndarray:
    scores = np.asarray(scores, dtype=np.float32)
    if scores.size == 0:
        return scores
    centered = scores - float(np.median(scores))
    scale = float(np.std(centered)) + 1e-8
    logits = np.clip(centered / scale, -12.0, 12.0)
    return 1.0 / (1.0 + np.exp(-logits))


def _robust_scores(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=np.float32)
    med = float(np.median(values))
    mad = float(np.median(np.abs(values - med))) + 1e-8
    return (values - med) / mad


def _mz_score(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=np.float32)
    med = float(np.median(values))
    std = float(np.std(values))
    if std < 1e-8:
        return np.zeros_like(values, dtype=np.float32)
    return (values - med) / std


def _trimmed_mean_flats(flats: torch.Tensor, trim_ratio: float) -> torch.Tensor:
    n = flats.size(0)
    trim_k = min(int(n * trim_ratio), max((n - 1) // 2, 0))
    sorted_vals, _ = flats.sort(dim=0)
    kept = sorted_vals[trim_k: n - trim_k] if n - 2 * trim_k > 0 else sorted_vals
    return kept.mean(dim=0)


def _median_flats(flats: torch.Tensor) -> torch.Tensor:
    return flats.median(dim=0).values


def _geometric_median_flats(flats: torch.Tensor, iters: int = 5) -> torch.Tensor:
    current = flats.mean(dim=0)
    for _ in range(max(iters, 1)):
        dists = torch.norm(flats - current.unsqueeze(0), dim=1).clamp_min(1e-8)
        weights = 1.0 / dists
        current = torch.sum(flats * (weights / weights.sum()).unsqueeze(1), dim=0)
    return current


def _robust_aggregate_flats(flats: torch.Tensor, aggregator: str = 'trimmed_mean', trim_ratio: float = 0.2, iters: int = 5) -> torch.Tensor:
    aggregator = str(aggregator).lower()
    if aggregator == 'median':
        return _median_flats(flats)
    if aggregator == 'rfa':
        return _geometric_median_flats(flats, iters=iters)
    return _trimmed_mean_flats(flats, trim_ratio=trim_ratio)


@dataclass
class _Cluster1D:
    centers: np.ndarray
    labels: np.ndarray
    inertia: float


def _kmeans_1d(values: np.ndarray, k: int, max_iters: int = 50) -> _Cluster1D:
    x = np.asarray(values, dtype=np.float32).reshape(-1)
    if x.size == 0:
        return _Cluster1D(centers=np.zeros(0, dtype=np.float32), labels=np.zeros(0, dtype=np.int64), inertia=0.0)
    unique = np.unique(x)
    k = max(1, min(int(k), len(unique)))
    if k == 1:
        center = np.array([float(x.mean())], dtype=np.float32)
        labels = np.zeros_like(x, dtype=np.int64)
        inertia = float(np.sum((x - center[0]) ** 2))
        return _Cluster1D(centers=center, labels=labels, inertia=inertia)
    init_idx = np.linspace(0, len(unique) - 1, num=k, dtype=int)
    centers = unique[init_idx].astype(np.float32)
    labels = np.zeros_like(x, dtype=np.int64)
    for _ in range(max_iters):
        d2 = np.abs(x[:, None] - centers[None, :])
        new_labels = np.argmin(d2, axis=1)
        new_centers = centers.copy()
        for j in range(k):
            mask = new_labels == j
            if np.any(mask):
                new_centers[j] = float(x[mask].mean())
        if np.array_equal(new_labels, labels) and np.allclose(new_centers, centers):
            labels = new_labels
            centers = new_centers
            break
        labels = new_labels
        centers = new_centers
    inertia = float(np.sum((x - centers[labels]) ** 2))
    return _Cluster1D(centers=centers, labels=labels, inertia=inertia)


def _gap_choose_k(values: np.ndarray, b: int = 8, max_k: int = 2, seed: int = 42) -> int:
    x = np.asarray(values, dtype=np.float32).reshape(-1)
    if x.size < 4 or float(np.std(x)) < 1e-8:
        return 1
    rng = np.random.default_rng(seed)
    ks = list(range(1, max_k + 1))
    mins, maxs = float(x.min()), float(x.max())
    if maxs - mins < 1e-8:
        return 1
    gaps: Dict[int, float] = {}
    sk: Dict[int, float] = {}
    for k in ks:
        wk = max(_kmeans_1d(x, k).inertia, 1e-8)
        ref_logs = []
        for _ in range(max(b, 1)):
            ref = rng.uniform(mins, maxs, size=x.shape[0]).astype(np.float32)
            ref_logs.append(math.log(max(_kmeans_1d(ref, k).inertia, 1e-8)))
        ref_logs_arr = np.asarray(ref_logs, dtype=np.float32)
        gaps[k] = float(np.mean(ref_logs_arr) - math.log(wk))
        sk[k] = float(np.std(ref_logs_arr) * math.sqrt(1.0 + 1.0 / max(b, 1)))
    for k in ks[:-1]:
        if gaps[k] >= gaps[k + 1] - sk[k + 1]:
            return k
    return ks[-1]


class FLDetectorPipeline:
    """Paper-faithful FLDetector-style detector.

    Key ingredients mirrored from the paper:
    - predict each client's update from historical updates and recent global-model
      differences;
    - compute Euclidean inconsistency distances and normalize them each round;
    - maintain moving-average suspicious scores over a temporal window;
    - use unsupervised 1-D clustering with a gap-style model-selection step;
    - remove detected clients and aggregate the survivors with a robust rule.
    """

    def __init__(self, cfg: dict):
        params = cfg['defense'].get('params', {})
        self.window_size = int(params.get('window_size', 5))
        self.gap_reference_samples = int(params.get('gap_reference_samples', 8))
        self.min_rounds_before_detection = int(params.get('min_rounds_before_detection', max(self.window_size, 3)))
        self.robust_aggregator = str(params.get('robust_aggregator', 'trimmed_mean')).lower()
        self.trim_ratio = float(params.get('trim_ratio', 0.2))
        self.rfa_iters = int(params.get('rfa_iters', 5))
        self.separation_margin = float(params.get('separation_margin', 0.15))
        self.permanent_blacklist = bool(params.get('permanent_blacklist', True))
        self.seed = int(cfg.get('seed', 42))
        self.round_idx = 0
        self.prev_global_flat: Optional[torch.Tensor] = None
        self.prev_mean_update: Optional[torch.Tensor] = None
        self.delta_w_history: List[torch.Tensor] = []
        self.delta_g_history: List[torch.Tensor] = []
        self.prev_update_by_cid: Dict[int, torch.Tensor] = {}
        self.distance_history_by_cid: Dict[int, List[float]] = {}
        self.detected_client_ids: set[int] = set()

    def state_dict(self):
        return {
            'round_idx': self.round_idx,
            'prev_global_flat': self.prev_global_flat,
            'prev_mean_update': self.prev_mean_update,
            'delta_w_history': self.delta_w_history,
            'delta_g_history': self.delta_g_history,
            'prev_update_by_cid': self.prev_update_by_cid,
            'distance_history_by_cid': self.distance_history_by_cid,
            'detected_client_ids': sorted(self.detected_client_ids),
        }

    def load_state_dict(self, state):
        self.round_idx = int(state.get('round_idx', 0))
        self.prev_global_flat = state.get('prev_global_flat')
        self.prev_mean_update = state.get('prev_mean_update')
        self.delta_w_history = list(state.get('delta_w_history', []))
        self.delta_g_history = list(state.get('delta_g_history', []))
        self.prev_update_by_cid = dict(state.get('prev_update_by_cid', {}))
        self.distance_history_by_cid = {int(k): list(v) for k, v in state.get('distance_history_by_cid', {}).items()}
        self.detected_client_ids = set(state.get('detected_client_ids', []))

    def _history_hvp(self, v: torch.Tensor) -> Optional[torch.Tensor]:
        if len(self.delta_w_history) == 0 or len(self.delta_w_history) != len(self.delta_g_history):
            return None
        s = torch.stack([x.float() for x in self.delta_w_history], dim=1)  # [p, m]
        y = torch.stack([x.float() for x in self.delta_g_history], dim=1)  # [p, m]
        gram = s.t() @ s + 1e-6 * torch.eye(s.size(1))
        coeff = torch.linalg.solve(gram, s.t() @ v.float())
        return y @ coeff

    def _aggregate_survivors(self, global_model: torch.nn.Module, reports: Sequence[dict], survivor_mask: np.ndarray) -> Tuple[torch.nn.Module, torch.Tensor]:
        keep_reports = [r for r, keep in zip(reports, survivor_mask.tolist()) if keep > 0.5]
        if not keep_reports:
            keep_reports = list(reports)
        flats = torch.stack([_flatten_update(r['update']).float() for r in keep_reports], dim=0)
        agg_flat = _robust_aggregate_flats(flats, aggregator=self.robust_aggregator, trim_ratio=self.trim_ratio, iters=self.rfa_iters)
        delta = _unflatten_like(agg_flat, keep_reports[0]['update'])
        return _apply_delta(global_model, delta), agg_flat

    def step(self, global_model: torch.nn.Module, reports: Sequence[dict]) -> Tuple[torch.nn.Module, dict]:
        self.round_idx += 1
        current_global_flat = _flatten_model_state(global_model)
        flats = [_flatten_update(r['update']).float() for r in reports]
        mean_update = torch.stack(flats, dim=0).mean(dim=0)
        delta_w = None if self.prev_global_flat is None else (current_global_flat - self.prev_global_flat).float()
        hvp = None if delta_w is None else self._history_hvp(delta_w)

        raw_distances = []
        predicted_updates = []
        for report, flat in zip(reports, flats):
            prev_update = self.prev_update_by_cid.get(report['cid'])
            if prev_update is None or hvp is None:
                pred = prev_update if prev_update is not None else flat
            else:
                pred = prev_update + hvp
            predicted_updates.append(pred)
            raw_distances.append(float(torch.norm(flat - pred, p=2).item()))
        raw_distances_arr = np.asarray(raw_distances, dtype=np.float32)
        normalized_dist = raw_distances_arr / max(float(np.sum(raw_distances_arr)), 1e-8)

        suspicious_scores = []
        for report, dist in zip(reports, normalized_dist.tolist()):
            cid = int(report['cid'])
            hist = list(self.distance_history_by_cid.get(cid, []))
            hist.append(float(dist))
            if len(hist) > self.window_size:
                hist = hist[-self.window_size:]
            self.distance_history_by_cid[cid] = hist
            suspicious_scores.append(float(np.mean(hist)))
        suspicious_scores_arr = np.asarray(suspicious_scores, dtype=np.float32)

        survivor_mask = np.ones(len(reports), dtype=np.float32)
        cluster_labels = np.zeros(len(reports), dtype=np.int64)
        currently_detected: List[int] = []
        if self.round_idx >= self.min_rounds_before_detection and len(reports) >= 4:
            chosen_k = _gap_choose_k(suspicious_scores_arr, b=self.gap_reference_samples, max_k=2, seed=self.seed + self.round_idx)
            if chosen_k >= 2:
                cluster = _kmeans_1d(suspicious_scores_arr, 2)
                cluster_means = [float(np.mean(suspicious_scores_arr[cluster.labels == idx])) for idx in range(2)]
                separation = abs(cluster_means[0] - cluster_means[1]) / (float(np.std(suspicious_scores_arr)) + 1e-8)
                if separation >= self.separation_margin:
                    malicious_cluster = int(np.argmax(cluster_means))
                    cluster_labels = cluster.labels
                    for idx, report in enumerate(reports):
                        if cluster.labels[idx] == malicious_cluster:
                            currently_detected.append(int(report['cid']))
                            survivor_mask[idx] = 0.0
        if self.detected_client_ids:
            for idx, report in enumerate(reports):
                if int(report['cid']) in self.detected_client_ids:
                    survivor_mask[idx] = 0.0
        if self.permanent_blacklist:
            self.detected_client_ids.update(currently_detected)

        global_model, agg_flat = self._aggregate_survivors(global_model, reports, survivor_mask)

        next_global_flat = _flatten_model_state(global_model)
        delta_w_current = (next_global_flat - current_global_flat).float()
        if self.prev_mean_update is not None:
            self.delta_w_history.append(delta_w_current.detach().cpu())
            self.delta_g_history.append((mean_update - self.prev_mean_update).detach().cpu())
            if len(self.delta_w_history) > self.window_size:
                self.delta_w_history = self.delta_w_history[-self.window_size:]
                self.delta_g_history = self.delta_g_history[-self.window_size:]
        self.prev_global_flat = current_global_flat.detach().cpu()
        self.prev_mean_update = mean_update.detach().cpu()
        for report, flat in zip(reports, flats):
            self.prev_update_by_cid[int(report['cid'])] = flat.detach().cpu()

        malicious_prob = _as_probability(suspicious_scores_arr)
        weights = survivor_mask / max(float(np.sum(survivor_mask)), 1.0)
        return global_model, {
            'client_ids': [int(r['cid']) for r in reports],
            'predicted_update_distance': raw_distances_arr.tolist(),
            'suspicion': suspicious_scores_arr.tolist(),
            'malicious_prob': malicious_prob.tolist(),
            'survivor_flag': survivor_mask.astype(int).tolist(),
            'weights': weights.tolist(),
            'detected_client_ids': sorted(self.detected_client_ids),
            'cluster_label': cluster_labels.tolist(),
            'avg_malicious_prob': float(np.mean(malicious_prob)) if len(malicious_prob) > 0 else 0.0,
            'aggregated_update_norm': float(torch.norm(agg_flat).item()),
        }


def fltrust_aggregate(global_model, reports, reference_update=None):
    """Approximate FLTrust using a server reference direction.

    If ``reference_update`` is provided, it is used as the trusted server update.
    Otherwise we fall back to the cohort mean, which is weaker and should be
    treated as a compact reference variant.
    """
    flats = [_flatten_update(r['update']).float() for r in reports]
    if reference_update is None:
        reference = torch.stack(flats, dim=0).mean(dim=0)
    else:
        reference = _flatten_update(reference_update).float()
    scores = torch.tensor([max(_cosine(v, reference), 0.0) for v in flats], dtype=torch.float32)
    if torch.sum(scores) <= 0:
        scores = torch.ones_like(scores)
    delta = _unflatten_like(_mean_update(reports, scores), reports[0]['update'])
    return _apply_delta(global_model, delta), {
        'client_ids': [r['cid'] for r in reports],
        'trust': (scores / scores.sum().clamp_min(1e-8)).tolist(),
    }


def contra_aggregate(global_model, reports, temperature: float = 5.0):
    """Simple consistency-weighted aggregation based on pairwise alignment."""
    flats = [_flatten_update(r['update']).float() for r in reports]
    n = len(flats)
    sim = torch.zeros(n, n, dtype=torch.float32)
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            sim[i, j] = max(_cosine(flats[i], flats[j]), 0.0)
    scores = torch.softmax(sim.mean(dim=1) * temperature, dim=0)
    delta = _unflatten_like(_mean_update(reports, scores), reports[0]['update'])
    return _apply_delta(global_model, delta), {
        'client_ids': [r['cid'] for r in reports],
        'weights': scores.tolist(),
    }


class FLESTPipeline:
    """Simple history-aware trust baseline.

    FLEST is treated here as a reputation-style filter that updates per-client
    trust from local loss stability and distance to the cohort mean.
    """
    def __init__(self, cfg):
        params = cfg['defense'].get('params', {})
        self.rho = float(params.get('rho', 0.8))
        self.tau = float(params.get('tau', 0.5))
        self.init_trust = float(params.get('init_trust', 0.5))
        self.trust_by_cid = {}
        self.prev_loss_by_cid = {}

    def state_dict(self):
        return {
            'trust_by_cid': dict(self.trust_by_cid),
            'prev_loss_by_cid': dict(self.prev_loss_by_cid),
        }

    def load_state_dict(self, state):
        self.trust_by_cid = dict(state.get('trust_by_cid', {}))
        self.prev_loss_by_cid = dict(state.get('prev_loss_by_cid', {}))

    def step(self, global_model, reports):
        flats = torch.stack([_flatten_update(r['update']).float() for r in reports], dim=0)
        centroid = flats.mean(dim=0)
        dists = torch.norm(flats - centroid.unsqueeze(0), dim=1).numpy()
        if np.std(dists) < 1e-8:
            dist_score = np.zeros_like(dists)
        else:
            dist_score = (dists - np.mean(dists)) / (np.std(dists) + 1e-8)
        dist_score = 1.0 / (1.0 + np.exp(dist_score))

        new_trust = []
        for i, r in enumerate(reports):
            cid = r['cid']
            prev_t = self.trust_by_cid.get(cid, self.init_trust)
            prev_loss = self.prev_loss_by_cid.get(cid, r['loss'])
            stability = 1.0 / (1.0 + abs(r['loss'] - prev_loss))
            score = 0.5 * dist_score[i] + 0.5 * stability
            t = self.rho * prev_t + (1.0 - self.rho) * score
            new_trust.append(float(np.clip(t, 0.0, 1.0)))
            self.trust_by_cid[cid] = float(np.clip(t, 0.0, 1.0))
            self.prev_loss_by_cid[cid] = float(r['loss'])

        weights = torch.tensor(new_trust, dtype=torch.float32)
        survivor = (weights >= self.tau).float()
        if survivor.sum() <= 0:
            survivor = torch.ones_like(survivor)
        weights = survivor * weights
        if weights.sum() <= 0:
            weights = torch.ones_like(weights)
        delta = _unflatten_like(_mean_update(reports, weights), reports[0]['update'])
        return _apply_delta(global_model, delta), {
            'client_ids': [r['cid'] for r in reports],
            'trust': new_trust,
            'survivor_flag': survivor.int().tolist(),
            'weights': (weights / weights.sum().clamp_min(1e-8)).tolist(),
        }


class DByzSGDMPipeline:
    """Delayed-momentum D-Byz-SGDM / DeMoA-style server optimizer.

    The server maintains one cached momentum vector per client. Sampled clients
    refresh their cached momentum with the current update, while non-sampled
    clients decay their cached momentum by ``(1 - alpha * p)``. A robust
    aggregator is then applied to the entire cached momentum table, closely
    mirroring delayed momentum aggregation under partial participation.
    """

    def __init__(self, cfg):
        params = cfg['defense'].get('params', {})
        self.num_clients = int(cfg['federated']['num_clients'])
        self.participation_rate = float(cfg['federated']['participation_rate'])
        self.alpha = float(params.get('server_momentum', 0.9))
        self.trim_ratio = float(params.get('trim_ratio', 0.2))
        self.robust_aggregator = str(params.get('robust_aggregator', 'trimmed_mean')).lower()
        self.rfa_iters = int(params.get('rfa_iters', 5))
        self.global_step_size = float(params.get('global_step_size', 1.0))
        self.momentum_by_cid: Dict[int, torch.Tensor] = {}

    def state_dict(self):
        return {'momentum_by_cid': dict(self.momentum_by_cid)}

    def load_state_dict(self, state):
        self.momentum_by_cid = dict(state.get('momentum_by_cid', {}))

    def step(self, global_model, reports):
        reference_flat = _flatten_update(reports[0]['update']).float()
        decay = 1.0 - self.alpha * self.participation_rate
        sampled = {int(r['cid']): _flatten_update(r['update']).float() for r in reports}
        for cid in range(self.num_clients):
            prev = self.momentum_by_cid.get(cid)
            if prev is None:
                prev = torch.zeros_like(reference_flat)
            if cid in sampled:
                current = decay * prev + self.alpha * sampled[cid]
            else:
                current = decay * prev
            self.momentum_by_cid[cid] = current.detach().cpu()

        table = torch.stack([
            self.momentum_by_cid.get(cid, torch.zeros_like(reference_flat)).float()
            for cid in range(self.num_clients)
        ], dim=0)
        aggregated = _robust_aggregate_flats(table, aggregator=self.robust_aggregator, trim_ratio=self.trim_ratio, iters=self.rfa_iters)
        aggregated = aggregated * self.global_step_size
        delta = _unflatten_like(aggregated, reports[0]['update'])
        return _apply_delta(global_model, delta), {
            'client_ids': [int(r['cid']) for r in reports],
            'server_velocity_norm': float(torch.norm(aggregated).item()),
            'cached_clients': self.num_clients,
            'decay': float(decay),
            'weights': (torch.ones(len(reports), dtype=torch.float32) / max(len(reports), 1)).tolist(),
            'survivor_flag': [1 for _ in reports],
        }


def _topk_mask(flat: torch.Tensor, k: int) -> torch.Tensor:
    k = max(1, min(int(k), flat.numel()))
    _, idx = torch.topk(torch.abs(flat), k=k, largest=True, sorted=False)
    mask = torch.zeros_like(flat, dtype=torch.bool)
    mask[idx] = True
    return mask


def alignins_aggregate(global_model, reports, params: Optional[dict] = None):
    """Paper-faithful AlignIns re-implementation.

    AlignIns evaluates each update via:
    - temporal direction alignment (TDA) between the update and the latest
      global model;
    - masked principal-sign alignment (MPSA) over top-k important parameters;
    - median-based Z-score filtering on both statistics.
    """
    params = params or {}
    topk_ratio = float(params.get('topk_ratio', 0.05))
    tda_radius = float(params.get('tda_radius', 2.5))
    mpsa_radius = float(params.get('mpsa_radius', 2.5))

    flats = [_flatten_update(r['update']).float() for r in reports]
    model_flat = _flatten_model_state(global_model).float()
    principal_sign = torch.sign(torch.sum(torch.stack([torch.sign(v) for v in flats], dim=0), dim=0))
    principal_sign[principal_sign == 0] = 1.0

    tda = np.asarray([_cosine(v, model_flat) for v in flats], dtype=np.float32)
    k = max(1, int(round(topk_ratio * flats[0].numel())))
    mpsa = []
    for v in flats:
        mask = _topk_mask(v, k)
        mismatch = (torch.sign(v[mask]) != principal_sign[mask]).float().sum().item()
        sar = 1.0 - (mismatch / max(mask.sum().item(), 1.0))
        mpsa.append(float(np.clip(sar, 0.0, 1.0)))
    mpsa_arr = np.asarray(mpsa, dtype=np.float32)

    mz_tda = _mz_score(tda)
    mz_mpsa = _mz_score(mpsa_arr)
    survivor = ((np.abs(mz_tda) <= tda_radius) & (np.abs(mz_mpsa) <= mpsa_radius)).astype(np.float32)
    if survivor.sum() <= 0:
        survivor[:] = 1.0
    weights = survivor / max(float(survivor.sum()), 1.0)
    delta = _unflatten_like(_mean_update(reports, torch.tensor(weights, dtype=torch.float32)), reports[0]['update'])
    malicious_prob = np.clip(np.maximum(np.abs(mz_tda) / max(tda_radius, 1e-8), np.abs(mz_mpsa) / max(mpsa_radius, 1e-8)), 0.0, 1.0)
    return _apply_delta(global_model, delta), {
        'client_ids': [int(r['cid']) for r in reports],
        'tda': tda.tolist(),
        'mpsa': mpsa_arr.tolist(),
        'mz_tda': mz_tda.tolist(),
        'mz_mpsa': mz_mpsa.tolist(),
        'malicious_prob': malicious_prob.tolist(),
        'survivor_flag': survivor.astype(int).tolist(),
        'weights': weights.tolist(),
        'avg_malicious_prob': float(np.mean(malicious_prob)) if len(malicious_prob) > 0 else 0.0,
    }


def _layer_energy_proxy(update: TensorDict) -> torch.Tensor:
    pieces: List[torch.Tensor] = []
    for name, tensor in update.items():
        if not torch.is_floating_point(tensor):
            continue
        t = tensor.detach().cpu().float()
        if t.ndim >= 2:
            mat = t.reshape(t.shape[0], -1)
            row_energy = torch.norm(mat, dim=1)
            pieces.append(row_energy)
        else:
            pieces.append(torch.abs(t.reshape(-1)))
    if not pieces:
        return torch.zeros(1, dtype=torch.float32)
    return torch.cat(pieces, dim=0)


def _cbe_vector(update: TensorDict, topk_ratio: float) -> torch.Tensor:
    parts: List[torch.Tensor] = []
    for _, tensor in update.items():
        if not torch.is_floating_point(tensor):
            continue
        t = tensor.detach().cpu().float()
        if t.ndim >= 2:
            energies = torch.norm(t.reshape(t.shape[0], -1), dim=1)
        else:
            energies = torch.abs(t.reshape(-1))
        if energies.numel() == 0:
            continue
        k = max(1, int(math.ceil(energies.numel() * topk_ratio)))
        topk = torch.topk(energies, k=min(k, energies.numel()), largest=True).values
        parts.append(topk.sort(descending=True).values)
    if not parts:
        return torch.zeros(1, dtype=torch.float32)
    return torch.cat(parts, dim=0)


def _wasserstein_1d(a: torch.Tensor, b: torch.Tensor) -> float:
    a_sorted = torch.sort(a.float())[0]
    b_sorted = torch.sort(b.float())[0]
    if a_sorted.numel() == b_sorted.numel():
        return float(torch.mean(torch.abs(a_sorted - b_sorted)).item())
    m = max(a_sorted.numel(), b_sorted.numel())
    a_interp = torch.nn.functional.interpolate(a_sorted.view(1, 1, -1), size=m, mode='linear', align_corners=False).view(-1)
    b_interp = torch.nn.functional.interpolate(b_sorted.view(1, 1, -1), size=m, mode='linear', align_corners=False).view(-1)
    return float(torch.mean(torch.abs(a_interp - b_interp)).item())


def _wasserstein_two_medoids(cbes: Sequence[torch.Tensor], max_iters: int = 10) -> np.ndarray:
    n = len(cbes)
    if n <= 1:
        return np.zeros(n, dtype=np.int64)
    norms = np.asarray([float(torch.norm(v).item()) for v in cbes], dtype=np.float32)
    medoids = [int(np.argmin(norms)), int(np.argmax(norms))]
    labels = np.zeros(n, dtype=np.int64)
    dist_cache: Dict[Tuple[int, int], float] = {}

    def dist(i: int, j: int) -> float:
        key = (min(i, j), max(i, j))
        if key not in dist_cache:
            dist_cache[key] = _wasserstein_1d(cbes[key[0]], cbes[key[1]])
        return dist_cache[key]

    for _ in range(max_iters):
        changed = False
        for i in range(n):
            d0 = dist(i, medoids[0])
            d1 = dist(i, medoids[1])
            new_label = 0 if d0 <= d1 else 1
            if labels[i] != new_label:
                labels[i] = new_label
                changed = True
        new_medoids = medoids.copy()
        for label in [0, 1]:
            idx = np.where(labels == label)[0]
            if len(idx) == 0:
                continue
            best = min(idx, key=lambda candidate: sum(dist(candidate, int(j)) for j in idx))
            new_medoids[label] = int(best)
        if not changed and new_medoids == medoids:
            break
        medoids = new_medoids
    return labels


def mars_aggregate(global_model, reports, params: Optional[dict] = None):
    """Paper-faithful MARS-style re-implementation using update-level BE proxies.

    The original method computes backdoor energy (BE) per neuron, extracts the
    top κ%% concentrated backdoor energy (CBE) values for each layer, then uses
    Wasserstein-distance clustering to separate benign and malicious models.
    Because this starter repository exchanges local updates instead of full local
    models and does not keep a clean triggerable validation set on the server,
    we approximate BE with per-neuron update-energy proxies while retaining the
    CBE extraction and Wasserstein-based clustering stages.
    """
    params = params or {}
    topk_ratio = float(params.get('topk_ratio', 0.05))
    cluster_eps = float(params.get('cluster_eps', 0.02))

    cbes = [_cbe_vector(r['update'], topk_ratio=topk_ratio) for r in reports]
    labels = _wasserstein_two_medoids(cbes)
    cluster0 = np.where(labels == 0)[0]
    cluster1 = np.where(labels == 1)[0]
    if len(cluster0) == 0 or len(cluster1) == 0:
        survivor = np.ones(len(reports), dtype=np.float32)
        benign_center = torch.mean(torch.stack(cbes, dim=0), dim=0)
        cluster_distance = 0.0
    else:
        center0 = torch.mean(torch.stack([cbes[i] for i in cluster0], dim=0), dim=0)
        center1 = torch.mean(torch.stack([cbes[i] for i in cluster1], dim=0), dim=0)
        cluster_distance = _wasserstein_1d(center0, center1)
        if cluster_distance <= cluster_eps:
            survivor = np.ones(len(reports), dtype=np.float32)
            benign_center = torch.mean(torch.stack(cbes, dim=0), dim=0)
        else:
            benign_label = 0 if torch.norm(center0).item() <= torch.norm(center1).item() else 1
            survivor = (labels == benign_label).astype(np.float32)
            benign_center = center0 if benign_label == 0 else center1
    if survivor.sum() <= 0:
        survivor[:] = 1.0
    weights = survivor / max(float(survivor.sum()), 1.0)
    delta = _unflatten_like(_mean_update(reports, torch.tensor(weights, dtype=torch.float32)), reports[0]['update'])

    malignity = []
    for cbe in cbes:
        benign_dist = _wasserstein_1d(cbe, benign_center)
        malignity.append(float(benign_dist))
    malignity_arr = np.asarray(malignity, dtype=np.float32)
    malicious_prob = _as_probability(malignity_arr)
    return _apply_delta(global_model, delta), {
        'client_ids': [int(r['cid']) for r in reports],
        'malicious_prob': malicious_prob.tolist(),
        'backdoor_energy_proxy': malignity_arr.tolist(),
        'cluster_label': labels.astype(int).tolist(),
        'survivor_flag': survivor.astype(int).tolist(),
        'weights': weights.tolist(),
        'cluster_distance': float(cluster_distance),
        'avg_malicious_prob': float(np.mean(malicious_prob)) if len(malicious_prob) > 0 else 0.0,
    }
