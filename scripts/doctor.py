"""Runtime environment diagnostics for the DTG-BlockFL research framework."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check_torch_stack(expect_cuda: bool = False):
    print('[doctor] Python:', sys.version.split()[0])
    try:
        import torch
        print('[doctor] torch:', torch.__version__)
        print('[doctor] torch.version.cuda:', torch.version.cuda)
        print('[doctor] cuda_available:', torch.cuda.is_available())
        print('[doctor] device_count:', torch.cuda.device_count())
        if torch.cuda.is_available():
            for idx in range(torch.cuda.device_count()):
                print(f"[doctor] gpu[{idx}] name:", torch.cuda.get_device_name(idx))
        else:
            print('[doctor] 当前环境没有可用 CUDA。')
            if torch.version.cuda is None:
                print('[doctor] 这通常说明你装的是 CPU 版 PyTorch 轮子。')
            else:
                print('[doctor] 这通常说明显卡驱动/CUDA 运行环境不满足当前 PyTorch 版本。')
    except Exception as e:
        print('[doctor] torch import failed:', e)
        return False

    try:
        import torchvision
        print('[doctor] torchvision:', torchvision.__version__)
    except Exception as e:
        print('[doctor] torchvision import failed:', e)
        print('[doctor] Fix: create a fresh Python 3.10 env, install requirements-cpu-pytorch.txt or requirements-cu118-pytorch.txt first, then requirements.txt')
        return False

    if expect_cuda and not torch.cuda.is_available():
        print('[doctor] status: FAIL (期待 GPU 模式，但当前 CUDA 不可用)')
        return False
    return True


def check_files():
    ok = True
    needed = [
        ROOT / 'run.py',
        ROOT / 'configs' / 'smoke_femnist_dtg.yaml',
        ROOT / 'data' / 'processed' / 'femnist_cache.pt',
    ]
    for fp in needed:
        exists = fp.exists()
        print(f'[doctor] exists {fp.relative_to(ROOT)}: {exists}')
        ok = ok and exists
    return ok


def run_smoke():
    cmd = [sys.executable, 'run.py', '--config', 'configs/smoke_femnist_dtg.yaml', '--tag', 'doctor']
    print('[doctor] running smoke:', ' '.join(cmd))
    proc = subprocess.run(cmd, cwd=ROOT, text=True)
    return proc.returncode == 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run_smoke', action='store_true')
    parser.add_argument('--expect_cuda', action='store_true')
    args = parser.parse_args()

    ok = check_torch_stack(expect_cuda=args.expect_cuda) and check_files()
    if args.run_smoke:
        ok = run_smoke() and ok
    if ok:
        print('[doctor] status: PASS')
    else:
        print('[doctor] status: FAIL')
        sys.exit(1)


if __name__ == '__main__':
    main()
