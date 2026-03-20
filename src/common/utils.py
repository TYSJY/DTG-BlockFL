"""Shared utility functions."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
import yaml


def load_yaml(path: str):
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def ensure_dir(path: str):
    Path(path).mkdir(parents=True, exist_ok=True)


def flatten_dict(d, parent_key='', sep='.'):
    items = {}
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.update(flatten_dict(v, new_key, sep=sep))
        else:
            items[new_key] = v
    return items


def infer_value(raw: str):
    """Infer a Python value from a CLI string.

    Supported examples:
    - 10 -> int
    - 0.3 -> float
    - true/false -> bool
    - null -> None
    - [1,2] / {"a":1} -> JSON
    - everything else -> string
    """
    text = raw.strip()
    low = text.lower()
    if low == 'true':
        return True
    if low == 'false':
        return False
    if low in {'null', 'none'}:
        return None
    try:
        return json.loads(text)
    except Exception:
        pass
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        pass
    return text


def deep_update(cfg: dict, dotted_key: str, value):
    """Set cfg[a][b][c] from dotted path 'a.b.c'."""
    parts = dotted_key.split('.')
    cur = cfg
    for key in parts[:-1]:
        if key not in cur or not isinstance(cur[key], dict):
            cur[key] = {}
        cur = cur[key]
    cur[parts[-1]] = value
    return cfg


def apply_overrides(cfg: dict, overrides: list[str] | None):
    cfg = deepcopy(cfg)
    for item in overrides or []:
        if '=' not in item:
            raise ValueError(f"Override must be key=value, got: {item}")
        key, raw_value = item.split('=', 1)
        deep_update(cfg, key, infer_value(raw_value))
    return cfg


def clone_cfg(cfg: dict):
    return deepcopy(cfg)
