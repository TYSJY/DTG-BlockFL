# 投稿实验执行路线图（v13）

## 第一阶段：先验证主方法链路
1. `configs/smoke_femnist_dtg.yaml`
2. `configs/mnist_labelflip.yaml`
3. `configs/cifar10_stealth_backdoor.yaml`

## 第二阶段：跑论文主方法矩阵
```bash
python scripts/build_paper_manifests.py
python scripts/launch_experiments.py --manifest manifests/paper_full_v13.yaml --max_workers 1
```

## 第三阶段：跑强基线子集
```bash
python scripts/launch_experiments.py --manifest manifests/paper_strict_backdoor_v13.yaml --max_workers 1
```

## 第四阶段：汇总并检查覆盖率
```bash
python scripts/summarize_results.py
python scripts/check_paper_coverage.py --run_csv outputs/metrics/run_summary.csv --report_out outputs/registry/paper_coverage_report.json
python scripts/export_paper_tables.py --run_csv outputs/metrics/run_summary.csv --grouped_csv outputs/metrics/grouped_summary.csv --outdir outputs/paper_tables
```

## 第五阶段：收集投稿附件
```bash
python scripts/collect_paper_artifacts.py --dest paper_artifacts
```

## 建议
- 先跑 DTG 主方法全矩阵，再跑严格强基线子集。
- 先确保 CIFAR-10 / FEMNIST / CIFAR-100 这三块拿到稳定结果。
- 若时间有限，优先保证主表、backdoor 子表、ablation、overhead 四部分闭环。
