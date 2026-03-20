# 代码结构说明（提交版表述）

## 根目录
- `run.py`：主入口，负责读取配置、初始化实验并启动联邦训练
- `README.md`：项目说明与运行方式
- `requirements*.txt`：依赖列表
- `WIN_MENU.bat`：根目录 Windows 统一入口；`launchers/windows/*.bat`：整理后的 Windows 启动器
- `CHANGELOG_*.md`：版本变更记录

## configs/
单实验配置层。每个 YAML 定义一组“数据集 + 攻击 + 防御 + 训练参数”。

## manifests/
批量实验调度层。每个 manifest 定义一组需要顺序运行的实验计划。

## scripts/
工具层，包括：
- 环境安装
- 数据准备
- 项目诊断
- 批量实验启动
- 结果汇总
- 画图与制表

## src/
核心源码层：
- `attacks/`：攻击实现
- `audit/`：审计记录与回放检查
- `common/`：公共工具与指标
- `data/`：数据集和联邦划分
- `defenses/`：防御方法与聚合器
- `eval/`：专项评估
- `fl/`：联邦训练主流程
- `models/`：模型定义与工厂

## outputs/
实验结果目录：
- `metrics/`：指标日志
- `logs/`：详细日志
- `registry/`：批量实验登记信息
- `figures/`：图表
- `tensorboard/`：TensorBoard 输出
