# 投稿级实验仓库补齐清单（v13）

本文件用于把当前仓库从“展示 / 复现仓库”推进到“可支撑论文投稿的实验仓库”。

## 目前已经补齐的内容

- 修正了 paper-to-code 映射文档，避免指向不存在的实现路径。
- 明确区分“仓库内直接实现基线”和“compact baseline-style reproductions”。
- 新增 paper manifest 生成脚本、paper 覆盖检查脚本、paper 产物收集脚本。
- 新增统一的 paper 表格导出脚本，可从真实运行结果自动生成主表、检测表、信任表、开销表。
- 新增完整实验矩阵 manifest，不再只停留在 smoke / subset 级别。

## 仍需要你本地实际运行后补齐的内容

1. 主结果矩阵
- 5 数据集 × 6 攻击 × 多 baseline × 5 seeds 的真实运行结果
- 每个 run 都需要在 `outputs/metrics/*.jsonl` 中保留原始轨迹

2. 强基线可信度
- 将 FLDetector / AlignIns / MARS / D-Byz-SGDM 等替换为官方实现或更严格复现版本
- 或在论文中明确写成 baseline-style reproductions

3. 图表资产
- 用真实结果生成 Table 1–7 对应 CSV
- 再据此画 Figure 2–8

4. 审计口径一致性
- 当前仓库是 pseudo-chain metadata logging
- 论文与 README 必须统一表述为 lightweight audit prototype / metadata-only pseudo-chain

## 建议投稿前最小闭环

至少做到以下四点：
- `manifests/paper_full_v13.yaml` 全部跑完
- `scripts/check_paper_coverage.py` 检查通过
- `scripts/export_paper_tables.py` 自动导出主表
- `paper_artifacts/` 目录下具备 run_summary、grouped_summary、paper_tables、coverage_report
