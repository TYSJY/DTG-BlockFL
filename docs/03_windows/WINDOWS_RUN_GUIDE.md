# Windows 专用运行说明（v6 trend-first pack）

## 1. 推荐环境
- Python 3.10
- conda 环境名：`dtgblockfl`
- **第一次先用 CPU 跑通**，确认主方法链路没问题，再切 CUDA

## 2. 创建环境
```powershell
conda create -n dtgblockfl python=3.10 -y
conda activate dtgblockfl
pip install -r requirements-cpu-pytorch.txt
pip install -r requirements.txt
```

CUDA 11.8：
```powershell
pip install -r requirements-cu118-pytorch.txt
pip install -r requirements.txt
```

也可以直接执行：
```powershell
./scripts/setup_env.ps1
```
默认就是 CPU first。要改成 CUDA，再执行前设置：
```powershell
$env:USE_CUDA=1
```

## 3. 先做 doctor 检查
```powershell
python scripts/doctor.py
python scripts/validate_project.py
```

如果你想直接顺手跑一个自检 smoke：
```powershell
python scripts/doctor.py --run_smoke
```

## 4. 最稳的首次运行顺序
1. `python run.py --config configs/smoke_femnist_dtg.yaml`
2. `python run.py --config configs/mnist_labelflip.yaml --set federated.rounds=5 federated.local_epochs=1 federated.num_clients=20`
3. `python scripts/launch_experiments.py --manifest manifests/trend_baselines_quick.yaml --max_workers 1`
4. `python scripts/launch_experiments.py --manifest manifests/trend_attacks_quick.yaml --max_workers 1`
5. 环境没问题后，再跑 `manifests/trend_cifar_quick.yaml`

## 5. 现在最适合你的执行目标
如果你的目标是“主方法先跑起来，并做出大部分趋势性实验”，推荐优先顺序：
1. smoke_femnist_dtg
2. MNIST label-flip 下 DTG vs FedAvg/Krum/RFA/FLTrust/FLDetector
3. FEMNIST label-flip + gaussian_poison
4. CIFAR-10 backdoor / stealth backdoor 子集

## 6. 常见问题
- `torchvision::nms does not exist`：基本就是 torch/torchvision 版本不匹配。删环境，按 pinned requirement files 重装，不要直接随手 `pip install torch torchvision`。
- Windows 卡住：先执行 `$env:OMP_NUM_THREADS=1; $env:MKL_NUM_THREADS=1`。
- FEMNIST 用户不够：先把 `federated.num_clients` 改成 10，并设置 `dataset.femnist.min_samples_per_user=1`。
- 某些 client 空集导致报错：v6 已经加了 partition rebalance；如果你自己把 `num_clients` 调得特别大，仍然建议适当降低。
