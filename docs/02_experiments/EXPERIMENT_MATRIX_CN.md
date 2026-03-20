# EXPERIMENT_MATRIX_CN

## 实验层次

### A. 系统自检
- `configs/smoke_mnist_fedavg.yaml`
- `configs/smoke_mnist_labelflip.yaml`
- `configs/smoke_femnist_dtg.yaml`

### B. 主方法趋势实验
- `manifests/trend_baselines_quick.yaml`
- `manifests/trend_attacks_quick.yaml`

### C. CIFAR / 后门重点实验
- `manifests/trend_cifar_quick.yaml`
- `manifests/paper_backdoor_subset.yaml`

### D. 更完整的论文主实验
- `manifests/paper_main.yaml`
- `manifests/paper_baselines_mnist.yaml`

### E. 消融与模块解释实验
- `configs/dtg_ablation.yaml`
- `manifests/dtg_ablation.yaml`
- `manifests/paper_ablation_full.yaml`

## 主要对比关系
- DTG vs classical robust aggregation
- DTG vs trust / detection baselines
- DTG vs strong backdoor-oriented methods
- full DTG vs ablated DTG variants
