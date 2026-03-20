"""Federated server orchestration."""

from __future__ import annotations

import copy
import json
import random
import time
from pathlib import Path
import torch
from src.common.logger import JsonlLogger
from src.common.metrics import safe_auroc, safe_auprc, tpr_at_fpr, expected_calibration_error_binary
from src.data.datamodule import build_federated_datasets
from src.models.factory import build_model
from src.fl.client import FLClient
from src.fl.sampler import sample_clients
from src.fl.trainer import evaluate_classifier
from torch.utils.data import DataLoader
from src.attacks.factory import build_attack
from src.defenses.fedavg import fedavg_aggregate
from src.defenses.robust import median_aggregate, trimmed_mean_aggregate, krum_aggregate, rfa_aggregate
from src.defenses.advanced import (
    fltrust_aggregate,
    FLDetectorPipeline,
    contra_aggregate,
    FLESTPipeline,
    DByzSGDMPipeline,
    alignins_aggregate,
    mars_aggregate,
)
from src.defenses.dtg_blockfl.pipeline import DTGBlockFLPipeline
from src.audit.pseudo_chain import PseudoChain
from src.audit.metadata_logger import build_round_records
from src.eval.test_backdoor import evaluate_backdoor_metrics


class FLServer:
    def __init__(self, cfg):
        self.cfg = cfg
        self.device = cfg['device'] if torch.cuda.is_available() and str(cfg['device']).startswith('cuda') else 'cpu'
        self.clients = []
        self.global_model = None
        self.test_set = None
        self.malicious_client_ids = set()
        self.attack = None
        self.dtg = None
        self.stateful_defense = None
        self.start_round = 1
        self.prev_trust_gap = None
        self.cumulative_chain_bytes = 0
        self.fltrust_reference_update = None
        self.logger = JsonlLogger(f"outputs/metrics/{cfg['experiment_name']}.jsonl")
        chain_path = f"outputs/logs/{cfg['experiment_name']}_pseudo_chain.jsonl"
        self.chain = PseudoChain(chain_path) if cfg.get('audit', {}).get('enabled', False) else None
        self.chain_path = Path(chain_path)

    def setup(self):
        client_sets, test_set = build_federated_datasets(self.cfg)
        self.test_set = test_set

        self.global_model = build_model(
            name=self.cfg['model']['name'],
            num_classes=self.cfg['dataset']['num_classes'],
            in_channels=self.cfg['dataset'].get('channels', 1),
        ).to(self.device)

        self.attack = build_attack(self.cfg)
        self._build_reference_update(client_sets)

        malicious_ratio = self.cfg['attack'].get('malicious_ratio', 0.0)
        num_clients = self.cfg['federated']['num_clients']
        num_malicious = int(num_clients * malicious_ratio)
        rng = random.Random(int(self.cfg.get('seed', 42)) + 9091)
        self.malicious_client_ids = set(rng.sample(range(num_clients), num_malicious)) if num_malicious > 0 else set()

        self.clients = []
        for cid, dataset in enumerate(client_sets):
            attack_obj = build_attack(self.cfg) if cid in self.malicious_client_ids else None
            client = FLClient(
                cid=cid,
                model_fn=None,
                dataset=dataset,
                cfg=self.cfg,
                is_malicious=(cid in self.malicious_client_ids),
                attack=attack_obj,
            )
            self.clients.append(client)

        defense_name = self.cfg['defense']['name'].lower()
        if defense_name == 'dtg_blockfl':
            self.dtg = DTGBlockFLPipeline(self.cfg)
            self.stateful_defense = self.dtg
        elif defense_name == 'fldetector':
            self.stateful_defense = FLDetectorPipeline(self.cfg)
        elif defense_name == 'flest':
            self.stateful_defense = FLESTPipeline(self.cfg)
        elif defense_name == 'd_byz_sgdm':
            self.stateful_defense = DByzSGDMPipeline(self.cfg)

        self._maybe_resume()


    def _build_reference_update(self, client_sets):
        defense_name = self.cfg['defense']['name'].lower()
        params = self.cfg['defense'].get('params', {})
        if defense_name != 'fltrust' or not bool(params.get('use_server_reference', True)):
            self.fltrust_reference_update = None
            return

        root_size = int(params.get('server_root_size', 128))
        if root_size <= 0 or len(client_sets) == 0:
            self.fltrust_reference_update = None
            return

        try:
            model = build_model(
                name=self.cfg['model']['name'],
                num_classes=self.cfg['dataset']['num_classes'],
                in_channels=self.cfg['dataset'].get('channels', 1),
            ).to(self.device)
            model.load_state_dict(copy.deepcopy(self.global_model.state_dict()))
            criterion = torch.nn.CrossEntropyLoss()
            dataset = client_sets[0]
            loader = DataLoader(dataset, batch_size=min(root_size, self.cfg['federated'].get('batch_size', 64)), shuffle=False)
            try:
                x, y = next(iter(loader))
            except StopIteration:
                self.fltrust_reference_update = None
                return
            x, y = x.to(self.device), y.to(self.device)
            model.train()
            model.zero_grad(set_to_none=True)
            logits = model(x)
            loss = criterion(logits, y)
            loss.backward()
            lr = float(self.cfg['federated'].get('lr', 0.01))
            reference = {}
            for name, param in model.named_parameters():
                if param.grad is None:
                    reference[name] = torch.zeros_like(param.detach().cpu())
                else:
                    reference[name] = (-lr * param.grad.detach()).cpu()
            self.fltrust_reference_update = reference
        except Exception:
            self.fltrust_reference_update = None

    def _maybe_resume(self):
        resume_path = self.cfg.get('resume', {}).get('path')
        if not resume_path:
            return
        ckpt = torch.load(resume_path, map_location='cpu')
        self.global_model.load_state_dict(ckpt['model_state'])
        self.global_model = self.global_model.to(self.device)
        self.start_round = int(ckpt.get('round', 0)) + 1
        self.malicious_client_ids = set(ckpt.get('malicious_client_ids', list(self.malicious_client_ids)))
        state = ckpt.get('stateful_defense_state') or ckpt.get('dtg_state')
        if self.stateful_defense is not None and state is not None:
            self.stateful_defense.load_state_dict(state)
        self.prev_trust_gap = ckpt.get('prev_trust_gap')
        self.cumulative_chain_bytes = int(ckpt.get('cumulative_chain_bytes', 0))
        print(f"Resumed from checkpoint: {resume_path} starting at round {self.start_round}")

    def _aggregate(self, reports):
        defense_name = self.cfg['defense']['name'].lower()
        diagnostics = None
        params = self.cfg['defense'].get('params', {})

        if defense_name == 'fedavg':
            self.global_model = fedavg_aggregate(self.global_model, reports)
        elif defense_name == 'median':
            self.global_model = median_aggregate(self.global_model, reports)
        elif defense_name == 'trimmed_mean':
            self.global_model = trimmed_mean_aggregate(
                self.global_model,
                reports,
                trim_ratio=params.get('trim_ratio', 0.2),
            )
        elif defense_name == 'krum':
            self.global_model = krum_aggregate(
                self.global_model,
                reports,
                byzantine_count=params.get('byzantine_count'),
            )
        elif defense_name == 'rfa':
            self.global_model = rfa_aggregate(self.global_model, reports, iters=params.get('iters', 3))
        elif defense_name == 'dtg_blockfl':
            self.global_model, diagnostics = self.dtg.step(self.global_model, reports)
        elif defense_name == 'fltrust':
            self.global_model, diagnostics = fltrust_aggregate(self.global_model, reports, reference_update=self.fltrust_reference_update)
        elif defense_name == 'fldetector':
            self.global_model, diagnostics = self.stateful_defense.step(self.global_model, reports)
        elif defense_name == 'contra':
            self.global_model, diagnostics = contra_aggregate(
                self.global_model,
                reports,
                temperature=params.get('temperature', 5.0),
            )
        elif defense_name == 'flest':
            self.global_model, diagnostics = self.stateful_defense.step(self.global_model, reports)
        elif defense_name == 'alignins':
            self.global_model, diagnostics = alignins_aggregate(self.global_model, reports, params=params)
        elif defense_name == 'mars':
            self.global_model, diagnostics = mars_aggregate(self.global_model, reports, params=params)
        elif defense_name == 'd_byz_sgdm':
            self.global_model, diagnostics = self.stateful_defense.step(self.global_model, reports)
        else:
            raise ValueError(f"Unsupported defense: {self.cfg['defense']['name']}")
        return diagnostics

    def _calc_detection_metrics(self, diagnostics):
        if diagnostics is None:
            return {}
        client_ids = diagnostics.get('client_ids', [])
        if not client_ids:
            return {}
        prob = diagnostics.get('malicious_prob')
        if prob is None:
            suspicion = diagnostics.get('suspicion')
            if suspicion is None:
                return {}
            prob = suspicion
        y_true = [1 if cid in self.malicious_client_ids else 0 for cid in client_ids]
        return {
            'det_auroc': safe_auroc(y_true, prob),
            'det_auprc': safe_auprc(y_true, prob),
            'det_tpr_at_fpr5': tpr_at_fpr(y_true, prob, target_fpr=0.05),
            'det_ece': expected_calibration_error_binary(y_true, prob),
        }

    def _round_stats(self, selected_ids, diagnostics):
        if diagnostics is None:
            return {}
        client_ids = diagnostics.get('client_ids', [])
        trust = diagnostics.get('trust', [])
        survivor = diagnostics.get('survivor_flag', [])
        weights = diagnostics.get('weights', [])

        benign_trust = [t for cid, t in zip(client_ids, trust) if cid not in self.malicious_client_ids]
        malicious_trust = [t for cid, t in zip(client_ids, trust) if cid in self.malicious_client_ids]
        benign_survivor = [s for cid, s in zip(client_ids, survivor) if cid not in self.malicious_client_ids]
        malicious_survivor = [s for cid, s in zip(client_ids, survivor) if cid in self.malicious_client_ids]
        effective_malicious_weight = sum(w for cid, w in zip(client_ids, weights) if cid in self.malicious_client_ids)

        false_benign_exclusion = 0.0
        if benign_survivor:
            false_benign_exclusion = 1.0 - (sum(benign_survivor) / len(benign_survivor))

        malicious_survivor_rate = 0.0
        if malicious_survivor:
            malicious_survivor_rate = sum(malicious_survivor) / len(malicious_survivor)

        avg_benign_trust = sum(benign_trust) / len(benign_trust) if benign_trust else 0.0
        avg_malicious_trust = sum(malicious_trust) / len(malicious_trust) if malicious_trust else 0.0
        trust_gap = avg_benign_trust - avg_malicious_trust
        gap_slope = None if self.prev_trust_gap is None else (trust_gap - self.prev_trust_gap)
        self.prev_trust_gap = trust_gap

        return {
            'avg_malicious_prob': diagnostics.get('avg_malicious_prob'),
            'avg_trust': diagnostics.get('avg_trust'),
            'avg_benign_trust': avg_benign_trust,
            'avg_malicious_trust': avg_malicious_trust,
            'trust_gap': trust_gap,
            'trust_gap_slope': gap_slope,
            'effective_malicious_weight': effective_malicious_weight,
            'false_benign_exclusion': false_benign_exclusion,
            'malicious_survivor_rate': malicious_survivor_rate,
            'selected_malicious_clients': sum(1 for cid in selected_ids if cid in self.malicious_client_ids),
        }

    def _save_checkpoint(self, round_id):
        ckpt_cfg = self.cfg.get('checkpoint', {})
        if not ckpt_cfg.get('enabled', False):
            return
        every = int(ckpt_cfg.get('every_rounds', 0))
        if every <= 0 or round_id % every != 0:
            return
        path = Path(ckpt_cfg.get('dir', 'outputs/ckpts'))
        path.mkdir(parents=True, exist_ok=True)
        torch.save({
            'round': round_id,
            'model_state': copy.deepcopy(self.global_model.state_dict()),
            'cfg': self.cfg,
            'malicious_client_ids': sorted(self.malicious_client_ids),
            'stateful_defense_state': self.stateful_defense.state_dict() if self.stateful_defense is not None else None,
            'prev_trust_gap': self.prev_trust_gap,
            'cumulative_chain_bytes': self.cumulative_chain_bytes,
        }, path / f"{self.cfg['experiment_name']}_round{round_id}.pt")

    def _estimate_update_bytes(self, reports):
        total = 0
        for report in reports:
            for v in report['update'].values():
                total += int(v.numel() * v.element_size())
        return total

    def _audit_stats(self, reports, diagnostics, round_id):
        if self.chain is None or diagnostics is None:
            return {
                'extra_bytes_per_client_per_round': 0.0,
                'storage_growth_bytes': float(self.cumulative_chain_bytes),
                'audit_completeness': 0.0,
                'replay_latency_ms': None,
                'tamper_detectability': None,
            }

        records = build_round_records(round_id, reports, diagnostics)
        encoded = [json.dumps(r, ensure_ascii=False).encode('utf-8') + b'\n' for r in records]
        for record in records:
            self.chain.append(record)
        self.cumulative_chain_bytes += sum(len(x) for x in encoded)

        replay_latency_ms = None
        tamper_detectability = None
        if records:
            started = time.perf_counter()
            # Rebuild one metadata record and compare hashes as a lightweight replay check.
            rebuilt = build_round_records(round_id, [reports[0]], {
                'anomaly_scores': [records[0].get('anomaly_score')],
                'malicious_prob': [records[0].get('malicious_prob')],
                'trust_prev': [records[0].get('trust_prev')],
                'trust': [records[0].get('trust_new')],
                'survivor_flag': [records[0].get('survivor_flag')],
            })[0]
            replay_latency_ms = (time.perf_counter() - started) * 1000.0
            tamper_detectability = float(rebuilt['update_hash'] == records[0]['update_hash'])

        return {
            'extra_bytes_per_client_per_round': self.cumulative_chain_bytes / max(round_id * len(reports), 1),
            'storage_growth_bytes': float(self.cumulative_chain_bytes),
            'audit_completeness': len(records) / max(len(reports), 1),
            'replay_latency_ms': replay_latency_ms,
            'tamper_detectability': tamper_detectability,
        }

    def train(self):
        rounds = self.cfg['federated']['rounds']

        for round_id in range(self.start_round, rounds + 1):
            for cid in self.malicious_client_ids:
                attack_obj = getattr(self.clients[cid], 'attack', None)
                if attack_obj is not None and hasattr(attack_obj, 'set_round'):
                    attack_obj.set_round(round_id)

            selected_ids = sample_clients(
                num_clients=self.cfg['federated']['num_clients'],
                participation_rate=self.cfg['federated']['participation_rate'],
                seed=int(self.cfg.get('seed', 42)),
                round_id=round_id,
            )
            reports = [self.clients[cid].train_one_round(self.global_model) for cid in selected_ids]

            agg_started = time.perf_counter()
            diagnostics = self._aggregate(reports)
            extra_server_time_ms = (time.perf_counter() - agg_started) * 1000.0

            clean_metrics = evaluate_classifier(self.global_model, self.test_set, device=self.device)
            result = {
                'round': round_id,
                'experiment_name': self.cfg['experiment_name'],
                'seed': int(self.cfg.get('seed', 42)),
                'clean_loss': clean_metrics['loss'],
                'clean_accuracy': clean_metrics['accuracy'],
                'selected_clients': selected_ids,
                'defense': self.cfg['defense']['name'],
                'dataset': self.cfg['dataset']['name'],
                'attack': self.cfg['attack']['name'],
                'extra_server_time_ms': extra_server_time_ms,
                'extra_update_bytes_per_client': self._estimate_update_bytes(reports) / max(len(reports), 1),
            }

            attack_name = self.cfg['attack']['name'].lower()
            if self.cfg.get('eval', {}).get('backdoor', False) or attack_name in {'backdoor', 'stealth_backdoor'}:
                params = self.cfg['attack'].get('params', {})
                bd = evaluate_backdoor_metrics(
                    self.global_model,
                    self.test_set,
                    target_label=params.get('target_label', 0),
                    trigger_size=params.get('trigger_size', 3),
                    device=self.device,
                )
                result['backdoor_asr'] = bd['asr_non_target']
                result['triggered_accuracy_non_target'] = bd['triggered_accuracy_non_target']
                result['triggered_accuracy_all'] = bd['triggered_accuracy_all']
                result['robust_accuracy'] = bd['triggered_accuracy_non_target']
            else:
                result['robust_accuracy'] = clean_metrics['accuracy']

            result.update(self._round_stats(selected_ids, diagnostics))
            result.update(self._calc_detection_metrics(diagnostics))
            result.update(self._audit_stats(reports, diagnostics, round_id))

            self.logger.log(result)
            print(result)
            self._save_checkpoint(round_id)
