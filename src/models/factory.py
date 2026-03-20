"""Model factory with lazy imports.

This keeps FEMNIST and simple CNN runs from importing torchvision.models unless
ResNet-18 is explicitly requested.
"""


def build_model(name: str, num_classes: int, in_channels: int = 1):
    name = name.lower()
    if name == 'cnn2':
        from src.models.cnn2 import CNN2
        return CNN2(num_classes=num_classes, in_channels=in_channels)
    if name == 'cnn4':
        from src.models.cnn4 import CNN4
        return CNN4(num_classes=num_classes, in_channels=in_channels)
    if name == 'resnet18_small':
        from src.models.resnet18_small import ResNet18Small
        return ResNet18Small(num_classes=num_classes, in_channels=in_channels)
    raise ValueError(f'Unknown model name: {name}')
