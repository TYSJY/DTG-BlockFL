"""Federated client implementation."""

import copy
import torch
from torch.utils.data import DataLoader


class FLClient:
    def __init__(self, cid, model_fn, dataset, cfg, is_malicious=False, attack=None):
        self.cid = cid
        self.model_fn = model_fn
        self.dataset = dataset
        self.cfg = cfg
        self.is_malicious = is_malicious
        self.attack = attack

    def train_one_round(self, global_model):
        """Train locally and return update metadata.

        The client receives the global model, trains on its local dataset,
        and returns a model delta instead of raw data.
        """
        local_model = copy.deepcopy(global_model)
        local_model.train()

        requested_device = str(self.cfg.get('device', 'cpu'))
        device = requested_device if torch.cuda.is_available() and requested_device.startswith('cuda') else 'cpu'
        local_model.to(device)

        if len(self.dataset) == 0:
            return {
                'cid': self.cid,
                'update': self._compute_update(global_model, local_model),
                'loss': 0.0,
                'num_samples': 0,
            }

        batch_size = int(self.cfg['federated']['batch_size'])
        drop_last = bool(batch_size > 1 and len(self.dataset) > 1)
        loader = DataLoader(
            self.dataset,
            batch_size=batch_size,
            shuffle=True,
            drop_last=drop_last,
        )

        optimizer = torch.optim.SGD(
            local_model.parameters(),
            lr=self.cfg['federated']['lr'],
            momentum=self.cfg['federated']['momentum'],
            weight_decay=self.cfg['federated']['weight_decay'],
        )
        criterion = torch.nn.CrossEntropyLoss()

        losses = []
        for _ in range(self.cfg['federated']['local_epochs']):
            for x, y in loader:
                x, y = x.to(device), y.to(device)
                if self.is_malicious and self.attack is not None:
                    x, y = self.attack.poison_batch(x, y)

                optimizer.zero_grad()
                logits = local_model(x)
                loss = criterion(logits, y)
                loss.backward()
                optimizer.step()
                losses.append(float(loss.item()))

        update = self._compute_update(global_model, local_model)
        if self.is_malicious and self.attack is not None:
            update = self.attack.poison_update(update)

        return {
            'cid': self.cid,
            'update': update,
            'loss': sum(losses) / max(len(losses), 1),
            'num_samples': len(self.dataset),
        }

    @staticmethod
    def _compute_update(global_model, local_model):
        delta = {}
        global_state = global_model.state_dict()
        local_state = local_model.state_dict()
        for k in global_state.keys():
            global_tensor = global_state[k].detach().cpu()
            local_tensor = local_state[k].detach().cpu()
            if global_tensor.is_floating_point() or global_tensor.is_complex():
                delta[k] = (local_tensor - global_tensor)
            else:
                # Non-floating buffers (for example BatchNorm num_batches_tracked)
                # are not meaningful aggregation targets. Keep a zero delta so the
                # rest of the pipeline can safely ignore them.
                delta[k] = torch.zeros_like(global_tensor)
        return delta
