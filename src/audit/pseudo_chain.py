"""An append-only audit logger used to represent on-chain style metadata storage."""

import json
import time
from pathlib import Path


class PseudoChain:
    def __init__(self, save_path='outputs/logs/pseudo_chain.jsonl'):
        self.save_path = Path(save_path)
        self.save_path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, record: dict):
        payload = dict(record)
        payload['timestamp'] = int(time.time())
        with open(self.save_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(payload, ensure_ascii=False) + '\n')
