# REPRODUCIBILITY_CHECKLIST_CN

## 环境
- Python 3.10
- CPU 使用 `requirements-cpu-pytorch.txt`
- CUDA 11.8 使用 `requirements-cu118-pytorch.txt`
- 先运行 `scripts/doctor.py`
- 再运行 `scripts/validate_project.py`

## 数据
- MNIST / Fashion-MNIST / CIFAR-10 / CIFAR-100 可由 `scripts/prepare_data.py` 自动准备
- FEMNIST 需要 LEAF 风格原始 JSON，再运行 `scripts/prepare_femnist.py`

## 推荐首轮实验
1. smoke_femnist_dtg
2. trend_baselines_quick
3. trend_attacks_quick
4. trend_cifar_quick

## 输出检查
- `outputs/metrics/*.jsonl`
- `outputs/logs/*.jsonl`
- `outputs/registry/*.jsonl`
- `outputs/figures/`

## 汇总与画图
- `python scripts/summarize_results.py`
- `python scripts/summarize_registry.py`
- `python scripts/plot_metrics.py ...`
- `python scripts/plot_compare.py ...`
