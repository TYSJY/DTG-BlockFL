# 实验组合说明（提交版表述）

## 1. Sanity / Validation Runs
用于验证完整训练链路、日志链路、聚合链路和输出目录是否工作正常。
- `smoke_mnist_fedavg.yaml`
- `smoke_mnist_labelflip.yaml`
- `smoke_femnist_dtg.yaml`

## 2. Core Baseline Comparison
用于比较 DTG-BlockFL 与经典鲁棒聚合及信任/检测型基线的总体表现。
- `manifests/trend_baselines_quick.yaml`
- `manifests/paper_baselines_mnist.yaml`

## 3. Cross-Attack Robustness Evaluation
用于比较 DTG-BlockFL 在不同攻击族下的稳定性与泛化能力。
- `manifests/trend_attacks_quick.yaml`

## 4. Natural-Image Backdoor Evaluation
聚焦 CIFAR-10 / CIFAR-100 场景下的 backdoor 与 stealth-backdoor 对比。
- `configs/cifar10_backdoor.yaml`
- `configs/cifar10_stealth_backdoor.yaml`
- `configs/cifar100_backdoor.yaml`
- `manifests/trend_cifar_quick.yaml`
- `manifests/paper_backdoor_subset.yaml`

## 5. Ablation Studies
验证 anomaly、graph、history、hard filter、soft weighting 等模块的独立贡献。
- `configs/dtg_ablation.yaml`
- `manifests/dtg_ablation.yaml`
- `manifests/paper_ablation_full.yaml`

## 6. Reporting and Analysis
用于生成 run-level summary、grouped summary、paper-style tables 以及比较图。
- `scripts/summarize_results.py`
- `scripts/summarize_registry.py`
- `scripts/make_paper_table.py`
- `scripts/export_paper_tables.py`
- `scripts/plot_metrics.py`
- `scripts/plot_compare.py`
