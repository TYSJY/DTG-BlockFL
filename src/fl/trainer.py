"""Centralized evaluation helpers."""

import torch
from torch.utils.data import DataLoader
from src.common.metrics import accuracy_from_logits


def evaluate_classifier(model, dataset, batch_size=256, device='cpu'):
    model.eval()
    model.to(device)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)

    losses = []
    accs = []
    criterion = torch.nn.CrossEntropyLoss()

    with torch.no_grad():
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            logits = model(x)
            loss = criterion(logits, y)
            losses.append(float(loss.item()))
            accs.append(accuracy_from_logits(logits, y))

    return {
        'loss': sum(losses) / max(len(losses), 1),
        'accuracy': sum(accs) / max(len(accs), 1),
    }
