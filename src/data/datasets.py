"""Dataset construction functions with lazy imports.

Torchvision is imported only for datasets that actually need it, so FEMNIST can run
without pulling torchvision into the import chain.
"""

from src.data.partition_femnist import load_femnist_cache, FEMNISTCombinedDataset


def _torchvision_import_or_raise():
    try:
        from torchvision import datasets, transforms
        return datasets, transforms
    except Exception as e:
        raise RuntimeError(
            'Failed to import torchvision. This project expects the pinned PyTorch wheels '
            'from requirements-cpu-pytorch.txt or requirements-cu118-pytorch.txt. '
            'Create a fresh Python 3.10 environment, install one of those files first, '
            'then install requirements.txt. Original import error: ' + str(e)
        ) from e


def build_datasets(name: str, root: str):
    name = name.lower()
    aliases = {
        'fashion': 'fashion_mnist',
        'fashionmnist': 'fashion_mnist',
    }
    name = aliases.get(name, name)

    if name in {'mnist', 'fashion_mnist', 'cifar10', 'cifar100'}:
        datasets, transforms = _torchvision_import_or_raise()

        tf = transforms.ToTensor()
        if name == 'mnist':
            train = datasets.MNIST(root=root, train=True, download=True, transform=tf)
            test = datasets.MNIST(root=root, train=False, download=True, transform=tf)
            return train, test

        if name == 'fashion_mnist':
            train = datasets.FashionMNIST(root=root, train=True, download=True, transform=tf)
            test = datasets.FashionMNIST(root=root, train=False, download=True, transform=tf)
            return train, test

        if name == 'cifar10':
            train = datasets.CIFAR10(root=root, train=True, download=True, transform=tf)
            test = datasets.CIFAR10(root=root, train=False, download=True, transform=tf)
            return train, test

        train = datasets.CIFAR100(root=root, train=True, download=True, transform=tf)
        test = datasets.CIFAR100(root=root, train=False, download=True, transform=tf)
        return train, test

    if name == 'femnist':
        cache = load_femnist_cache()
        xs, ys = [], []
        for user in cache['test_users']:
            xs.extend(cache['test_data'][user]['x'])
            ys.extend(cache['test_data'][user]['y'])
        test = FEMNISTCombinedDataset(xs, ys)
        return cache, test

    raise ValueError(f'Unsupported dataset: {name}')
