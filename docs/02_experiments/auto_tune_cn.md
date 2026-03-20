# 自动调参功能（分阶段 + 带约束）

本项目现已支持：

- 分阶段自动调参
- 硬约束筛选
- Top-K 晋级到下一阶段
- 自动汇总 CSV
- 自动导出最佳参数 YAML
- 自动生成最终 Markdown 报告

## 核心命令

```bash
python scripts/auto_tune.py --spec tuning/auto_tune_smoke_femnist.yaml
```

也可以：

```bash
python scripts/auto_tune.py --spec tuning/auto_tune_mnist_quick.yaml --force_device cpu
python scripts/auto_tune.py --spec tuning/auto_tune_mnist_quick.yaml --force_device cuda
python scripts/auto_tune.py --spec tuning/auto_tune_mnist_quick.yaml --dry_run
```

## 推荐先跑哪个

### 新手最稳

```bash
python scripts/auto_tune.py --spec tuning/auto_tune_smoke_femnist.yaml
```

优点：
- 不依赖在线下载 MNIST/CIFAR
- 直接使用 FEMNIST 缓存
- 用来验证自动调参链路最稳

### 再跑论文风格快速版

```bash
python scripts/auto_tune.py --spec tuning/auto_tune_mnist_quick.yaml --force_device cpu
```

## 输出目录

输出默认写到：

```text
outputs/tuning/<spec_name>/
```

典型文件：

- `used_spec.yaml`
- `<stage_name>/planned_trials.jsonl`
- `<stage_name>/planned_runs.jsonl`
- `<stage_name>/run_registry.jsonl`
- `<stage_name>/stage_runs.csv`
- `<stage_name>/stage_trials_ranked.csv`
- `<stage_name>/stage_trials_feasible.csv`
- `<stage_name>/stage_trials_topk.csv`
- `all_trials_ranked.csv`
- `final_best_overrides.yaml`
- `final_best_resolved_config.yaml`
- `final_report.md`

## 支持的阶段模式

### 1）grid
直接对 `search_space` 做笛卡尔积。

### 2）refine_topk
基于上一阶段 Top-K 继续局部搜索。

当前支持两种策略：
- `one_at_a_time`
- `cartesian`

建议优先用 `one_at_a_time`。

## 约束示例

```yaml
constraints:
  - metric: final_clean_accuracy
    op: ">="
    value: 0.80
  - metric: final_effective_malicious_weight
    op: "<="
    value: 0.50
```

支持：`>` `>=` `<` `<=` `==` `!=` `in`

## 打分示例

```yaml
score:
  terms:
    - metric: final_robust_accuracy
      weight: 1.0
      goal: max
    - metric: final_trust_gap
      weight: 0.30
      goal: max
    - metric: final_effective_malicious_weight
      weight: 0.30
      goal: min
```

## 建议优先调哪些参数

建议先调 defense 核心参数：

- `defense.params.rho`
- `defense.params.tau`
- `defense.params.k`
- `defense.params.eta`
- `defense.params.alpha`
- `defense.params.beta`
- `defense.params.gamma`
- `defense.params.temporal_window`

第一版不建议把训练参数和 defense 参数同时大规模混调，不然论文解释会变乱。

## Windows 启动

直接运行：

```bat
WIN_MENU.bat
```

然后进入新的 **Auto tuning** 菜单。

现在菜单里新增了：

- Smoke spec CPU
- Smoke spec GPU
- MNIST quick CPU
- MNIST quick GPU
- 自定义 spec 路径 CPU
- 自定义 spec 路径 GPU
- 打开 `outputs/tuning` 目录

也可以直接双击：

- `launchers/windows/20_auto_tune_mnist_quick_cpu.bat`
- `launchers/windows/20_auto_tune_mnist_quick_gpu.bat`


## 说明

`auto_tune_smoke_femnist.yaml` 主要用于验证自动调参流程是否能跑通，不适合设置过严的精度约束。若看到 `feasible=0`，请优先检查 `stage_trials_ranked.csv` 的 `feasibility_reason` 列。
