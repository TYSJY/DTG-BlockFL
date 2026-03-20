# v6 使用说明（按“先跑主方法，再做趋势实验”设计）

这个版本解决下面三个实际问题：

1. 环境容易装歪，尤其是 `torchvision::nms does not exist`
2.  manifest 容易配置漂移
3. 一些 starter 工程细节

## 这次重点修了什么

- 环境脚本改成 **固定版本安装**：`requirements-cpu-pytorch.txt` / `requirements-cu118-pytorch.txt`
- 新增 `scripts/doctor.py`：先检查 torch / torchvision / cache / smoke
- Dirichlet 分区增加 **rebalance**：尽量避免 client 空集
- client 训练端增加空数据保护
- DTG 的 `temporal_window` 现在真正参与滚动 loss 历史
- `launch_experiments.py` 支持 **每个实验单独 base_config**
- 重写了误导性较强的 `paper_main.yaml` / `paper_backdoor_subset.yaml`
- 新增 3 份更适合测试的 manifest：
  - `manifests/trend_baselines_quick.yaml`
  - `manifests/trend_attacks_quick.yaml`
  - `manifests/trend_cifar_quick.yaml`

## 推荐执行顺序

### 第 1 步：先做环境检查
```bash
python scripts/doctor.py
python scripts/validate_project.py
```

### 第 2 步：先跑最稳的 smoke
```bash
python run.py --config configs/smoke_femnist_dtg.yaml
```

### 第 3 步：MNIST 上先看 baseline 趋势
```bash
python scripts/launch_experiments.py --manifest manifests/trend_baselines_quick.yaml --max_workers 1
```

### 第 4 步：再看攻击维度趋势
```bash
python scripts/launch_experiments.py --manifest manifests/trend_attacks_quick.yaml --max_workers 1
```

### 第 5 步：环境稳定后再上 CIFAR 子集
```bash
python scripts/launch_experiments.py --manifest manifests/trend_cifar_quick.yaml --max_workers 1
```

## 你应该如何理解这三个 manifest

### trend_baselines_quick
目标：
- 先看 DTG 相对 FedAvg / Krum / RFA / FLTrust / FLDetector 的趋势
- 轮数、client 数都压低，优先保证能跑

### trend_attacks_quick
目标：
- 先看 DTG 在不同攻击下的趋势
- 包含 MNIST / Fashion / FEMNIST
- FEMNIST 明确限制为 10 clients，直接兼容包内 cache

### trend_cifar_quick
目标：
- 等环境完全稳定后，再跑 CIFAR-10 backdoor / stealth backdoor 子集
- 不建议把它作为第一步

## 你现在最应该做什么

如果你是刚拿到本项目，建议只做这 4 条：

1. 建一个全新 conda 环境（Python 3.10）
2. 用 pinned requirement files 安装
3. 跑 `python scripts/doctor.py`
4. 跑 `python run.py --config configs/smoke_femnist_dtg.yaml`

只要这一步通过，说明 **DTG-BlockFL 主方法链已经活了**。后面再扩到 MNIST / FEMNIST / CIFAR，只是时间和规模问题，不再是“项目根本跑不通”的问题。
