"""Download public datasets used in the DTG-BlockFL research framework.

This script intentionally downloads only torchvision datasets directly.
FEMNIST is left as a manual extension because its preprocessing pipeline
usually depends on LEAF-style scripts.
"""

from pathlib import Path
from torchvision import datasets, transforms

ROOT = Path("./data/raw")
ROOT.mkdir(parents=True, exist_ok=True)

transform_gray = transforms.ToTensor()
transform_rgb = transforms.ToTensor()

print("Downloading MNIST...")
datasets.MNIST(root=ROOT, train=True, download=True, transform=transform_gray)
datasets.MNIST(root=ROOT, train=False, download=True, transform=transform_gray)

print("Downloading FashionMNIST...")
datasets.FashionMNIST(root=ROOT, train=True, download=True, transform=transform_gray)
datasets.FashionMNIST(root=ROOT, train=False, download=True, transform=transform_gray)

print("Downloading CIFAR10...")
datasets.CIFAR10(root=ROOT, train=True, download=True, transform=transform_rgb)
datasets.CIFAR10(root=ROOT, train=False, download=True, transform=transform_rgb)

print("Downloading CIFAR100...")
datasets.CIFAR100(root=ROOT, train=True, download=True, transform=transform_rgb)
datasets.CIFAR100(root=ROOT, train=False, download=True, transform=transform_rgb)

print("Done. Datasets are stored under data/raw/")
