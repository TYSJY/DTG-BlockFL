"""End-to-end DTG-BlockFL pipeline wrapper.

This version stores historical trust and loss state by client id instead of by the
position of a report in the current round. That makes trust evolution stable under
partial participation.
"""

import numpy as np
import torch
from src.defenses.dtg_blockfl.features import compute_features
from src.defenses.dtg_blockfl.anomaly import anomaly_probability
from src.defenses.dtg_blockfl.graph import build_topk_graph, graph_consistency
from src.defenses.dtg_blockfl.trust import normalize_quality, update_trust
from src.defenses.dtg_blockfl.aggregate import compute_weights, aggregate_updates


class DTGBlockFLPipeline:
    def __init__(self, cfg):
        params = cfg['defense']['params']
        self.params = params
        self.init_trust = float(params.get('init_trust', 0.5))
        self.temporal_window = max(int(params.get('temporal_window', 1)), 1)
        self.prev_losses_by_cid = {}
        self.loss_history_by_cid = {}
        self.vector_history_by_cid = {}
        self.prev_trust_by_cid = {}
        self.prev_trusted_centroid = None

    def state_dict(self):
        centroid = None
        if self.prev_trusted_centroid is not None:
            centroid = self.prev_trusted_centroid.detach().cpu()
        return {
            'prev_losses_by_cid': dict(self.prev_losses_by_cid),
            'loss_history_by_cid': {k: list(v) for k, v in self.loss_history_by_cid.items()},
            'vector_history_by_cid': {k: [x.detach().cpu() for x in v] for k, v in self.vector_history_by_cid.items()},
            'prev_trust_by_cid': dict(self.prev_trust_by_cid),
            'prev_trusted_centroid': centroid,
        }

    def load_state_dict(self, state):
        self.prev_losses_by_cid = dict(state.get('prev_losses_by_cid', {}))
        self.loss_history_by_cid = {k: list(v) for k, v in state.get('loss_history_by_cid', {}).items()}
        self.vector_history_by_cid = {k: list(v) for k, v in state.get('vector_history_by_cid', {}).items()}
        self.prev_trust_by_cid = dict(state.get('prev_trust_by_cid', {}))
        self.prev_trusted_centroid = state.get('prev_trusted_centroid')

    def _lookup_prev_trust(self, reports):
        return np.array([self.prev_trust_by_cid.get(r['cid'], self.init_trust) for r in reports], dtype=np.float32)

    def _reference_losses(self, reports):
        refs = {}
        for r in reports:
            cid = r['cid']
            hist = self.loss_history_by_cid.get(cid, [])
            if hist:
                refs[cid] = float(sum(hist) / len(hist))
            else:
                refs[cid] = float(self.prev_losses_by_cid.get(cid, r['loss']))
        return refs

    def _update_history(self, reports, vectors):
        for r, vec in zip(reports, vectors):
            cid = r['cid']
            loss_history = list(self.loss_history_by_cid.get(cid, []))
            loss_history.append(float(r['loss']))
            if len(loss_history) > self.temporal_window:
                loss_history = loss_history[-self.temporal_window:]
            self.loss_history_by_cid[cid] = loss_history
            self.prev_losses_by_cid[cid] = float(r['loss'])

            vector_history = list(self.vector_history_by_cid.get(cid, []))
            vector_history.append(vec.detach().cpu())
            if len(vector_history) > self.temporal_window:
                vector_history = vector_history[-self.temporal_window:]
            self.vector_history_by_cid[cid] = vector_history

    def step(self, global_model, reports):
        use_detection = bool(self.params.get('use_detection', True))
        use_graph = bool(self.params.get('use_graph', True))
        use_history = bool(self.params.get('use_history', True))
        use_hard_filter = bool(self.params.get('use_hard_filter', True))

        prev_trust = self._lookup_prev_trust(reports) if use_history else np.full(len(reports), self.init_trust, dtype=np.float32)
        reference_losses = self._reference_losses(reports) if use_history else {}

        features, vectors, feature_details = compute_features(
            reports,
            trusted_centroid=self.prev_trusted_centroid if use_history else None,
            prev_losses=reference_losses,
            history_vectors=self.vector_history_by_cid if use_history else None,
            eps=self.params.get('eps', 1e-8),
        )

        if use_detection:
            scores, probs, feature_z, lambda_weights = anomaly_probability(
                features,
                lambda_weights=self.params.get('lambda_weights', [0.20, 0.20, 0.20, 0.20, 0.20]),
                kappa=self.params.get('kappa', 1.0),
                b=self.params.get('b', 0.0),
            )
        else:
            scores = np.zeros(len(reports), dtype=np.float32)
            probs = np.zeros(len(reports), dtype=np.float32)
            feature_z = np.zeros_like(features)
            lambda_weights = np.ones(features.shape[1], dtype=np.float32) / max(features.shape[1], 1)

        if use_graph:
            adjacency = build_topk_graph(
                features,
                k=self.params.get('k', 5),
                eps=self.params.get('eps', 1e-8),
            )
            g = graph_consistency(adjacency, prev_trust, eps=self.params.get('eps', 1e-8))
        else:
            adjacency = np.zeros((len(reports), len(reports)), dtype=np.float32)
            g = np.zeros(len(reports), dtype=np.float32)

        if use_history:
            loss_deltas = [abs(r['loss'] - reference_losses.get(r['cid'], r['loss'])) for r in reports]
        else:
            loss_deltas = [0.0 for _ in reports]
        q = normalize_quality(loss_deltas)

        new_trust = update_trust(
            prev_trust,
            probs,
            g,
            q,
            rho=self.params.get('rho', 0.80),
            tau=self.params.get('tau', 0.60),
            eta=self.params.get('eta', 0.15),
            alpha=self.params.get('alpha', 0.45),
            beta=self.params.get('beta', 0.35),
            gamma=self.params.get('gamma', 0.20),
        )

        weights, survivor = compute_weights(
            trust=new_trust,
            prob=probs,
            tau=self.params.get('tau', 0.60),
            eps=self.params.get('eps', 1e-8),
            use_hard_filter=use_hard_filter,
        )

        global_model = aggregate_updates(global_model, reports, weights)

        if use_history:
            self._update_history(reports, vectors)
            for report, trust_value in zip(reports, new_trust):
                cid = report['cid']
                self.prev_trust_by_cid[cid] = float(trust_value)

            surviving_vectors = [vec for vec, s in zip(vectors, survivor) if s > 0]
            if len(surviving_vectors) > 0:
                self.prev_trusted_centroid = torch.mean(torch.stack(surviving_vectors), dim=0)
            else:
                self.prev_trusted_centroid = torch.mean(torch.stack(vectors), dim=0)

        diagnostics = {
            'client_ids': [r['cid'] for r in reports],
            'anomaly_scores': scores.tolist(),
            'malicious_prob': probs.tolist(),
            'trust_prev': prev_trust.tolist(),
            'trust': new_trust.tolist(),
            'survivor_flag': survivor.astype(int).tolist(),
            'weights': weights.tolist(),
            'loss_deltas': [float(x) for x in loss_deltas],
            'feature_details': feature_details,
            'feature_z': feature_z.tolist(),
            'lambda_weights': lambda_weights.tolist(),
            'graph_score': g.tolist(),
            'quality_score': q.tolist(),
            'avg_malicious_prob': float(np.mean(probs)),
            'avg_trust': float(np.mean(new_trust)),
        }
        return global_model, diagnostics
