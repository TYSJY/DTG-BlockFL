"""Attack factory."""

from src.attacks.label_flip import LabelFlipAttack
from src.attacks.gaussian_poison import GaussianPoisonAttack
from src.attacks.backdoor import BackdoorAttack
from src.attacks.model_replacement import ModelReplacementAttack
from src.attacks.stealth_backdoor import StealthBackdoorAttack
from src.attacks.slow_drift import SlowDriftAttack


def build_attack(cfg):
    attack_name = cfg['attack']['name'].lower()
    num_classes = cfg['dataset']['num_classes']
    params = cfg['attack'].get('params', {})

    if attack_name == 'none':
        return None
    if attack_name == 'label_flip':
        return LabelFlipAttack(num_classes=num_classes, mode=params.get('mode', 'cyclic'))
    if attack_name == 'gaussian_poison':
        return GaussianPoisonAttack(
            std_scale=params.get('std_scale', 0.5),
            update_scale=params.get('update_scale', 2.0),
        )
    if attack_name == 'backdoor':
        return BackdoorAttack(
            target_label=params.get('target_label', 0),
            trigger_size=params.get('trigger_size', 3),
            poison_fraction=params.get('poison_fraction', 0.3),
        )
    if attack_name == 'model_replacement':
        return ModelReplacementAttack(replacement_scale=params.get('replacement_scale', 8.0))
    if attack_name == 'stealth_backdoor':
        return StealthBackdoorAttack(
            target_label=params.get('target_label', 0),
            trigger_size=params.get('trigger_size', 3),
            poison_fraction=params.get('poison_fraction', 0.3),
            alignment_penalty=params.get('alignment_penalty', 0.05),
            norm_cap_multiplier=params.get('norm_cap_multiplier', 1.5),
        )
    if attack_name == 'slow_drift':
        return SlowDriftAttack(
            start_amp=params.get('start_amp', 0.15),
            end_amp=params.get('end_amp', 0.25),
            total_rounds=cfg['federated'].get('rounds', 100),
        )
    raise ValueError(f'Unsupported attack: {attack_name}')
