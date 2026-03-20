# DTG-BlockFL Windows 使用说明

本版本面向正式研究代码发布场景整理，目标是提供：
- 清晰的 CPU / GPU 双路径运行方式
- 自洽的实验组织与结果产出链路
- 统一的 Windows 快捷入口

## 推荐流程
- `第一次建议直接从根目录的 WIN_MENU.bat 进入；整理版已经把所有 Windows 启动器统一收纳到 launchers/windows/ 中。`

### CPU 路线
1. `WIN_MENU.bat` → Environment and doctor → Create or repair CPU env
2. `WIN_MENU.bat` → Environment and doctor → CPU doctor
3. `WIN_MENU.bat` → Environment and doctor → Validate project structure
4. `WIN_MENU.bat` → Quick tests → Smoke test CPU
5. `WIN_MENU.bat` → Quick tests → Very short MNIST quick test CPU
6. `WIN_MENU.bat` → Trend experiments → Baseline trend CPU
7. `WIN_MENU.bat` → Trend experiments → Attack trend CPU

### GPU 路线
1. `WIN_MENU.bat` → Environment and doctor → Create or repair GPU env
2. `WIN_MENU.bat` → Environment and doctor → GPU doctor
3. `WIN_MENU.bat` → Quick tests → Very short MNIST quick test GPU
4. `WIN_MENU.bat` → Trend experiments → Baseline trend GPU

## 输出目录
- `outputs/metrics/`：每轮指标日志
- `outputs/logs/`：详细日志与审计记录
- `outputs/registry/`：批量实验登记
- `outputs/figures/`：图表结果
- `outputs/tensorboard/`：TensorBoard 文件

## 常用入口
- `WIN_MENU.bat` → Result tools → Summarize CSV and registry：汇总结果表
- `WIN_MENU.bat` → Result tools → Plot from latest metrics：对最新实验出图
- `WIN_MENU.bat` → Result tools → Open outputs folder：快速查看输出
