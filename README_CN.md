# DTG-BlockFL（GitHub 公开版 v18）

这是一个面向**联邦学习安全研究**的公开仓库，核心方法为 DTG-BlockFL。仓库包含动态 trust graph、防御与攻击实现、批量实验清单、结果汇总脚本，以及 Windows 友好的运行入口。

## 仓库定位

这份 v18 是为了 **GitHub 公开发布** 整理过的版本，目标是做到：

- 可以直接 `git init && push`
- 不带个人机器路径
- 不带本地运行输出
- 不带数据缓存和处理结果
- 保留源码、配置、文档、清单与发布所需元信息

## 重要说明

- `DTG-BlockFL` 主方法直接在本仓库实现。
- 区块链部分是 **轻量 pseudo-chain 审计日志原型**，主要服务于可追溯性实验，不是生产级链上系统。
- 某些高级基线属于 **compact reproduction-style implementations**，用于受控对比，不等同于官方上游实现。
- 仓库中仍保留了部分历史文件名，例如 `paper_full_v13.yaml`，这是为了兼容旧脚本与实验路线，不代表当前公开版还是 v13。

## 当前目录结构

```text
README.md / README_CN.md      仓库首页说明
WIN_MENU.bat                  Windows 统一入口
launchers/windows/            Windows 启动器
docs/                         文档中心
configs/                      单次实验配置
manifests/                    批量实验清单
scripts/                      环境、诊断、汇总、画图脚本
src/                          核心源码
data/                         本地数据占位目录
outputs/                      运行输出占位目录
```

## 这版已经整理掉的内容

- 本机硬编码 Conda 路径
- `outputs/` 下的本地实验结果
- `paper_artifacts/outputs/` 下的派生产物
- `data/raw/` 与 `data/processed/` 下的本地数据文件
- `__pycache__` 与 `.pyc`
- 许可证与引用信息不一致的问题

## 安装方式

### CPU
```bash
conda create -n dtgblockfl python=3.10 -y
conda activate dtgblockfl
pip install -r requirements-cpu-pytorch.txt
pip install -r requirements.txt
```

### GPU（CUDA 11.8）
```bash
conda create -n dtgblockfl_gpu python=3.10 -y
conda activate dtgblockfl_gpu
pip install -r requirements-cu118-pytorch.txt
pip install -r requirements.txt
```

## Windows 推荐顺序

1. 双击 `WIN_MENU.bat`
2. 创建 CPU 或 GPU 环境
3. 先跑 `doctor`
4. 先做 smoke 测试
5. 再做 MNIST quick / trend / paper 清单

如果自动检测不到 Conda，可以先设置环境变量 `DTG_CONDA_HOME`。

## 数据准备

### 公共数据
```bash
python scripts/prepare_data.py
```

### FEMNIST
把 LEAF 风格的 FEMNIST JSON 放到：
- `data/raw/femnist/train/`
- `data/raw/femnist/test/`

然后执行：
```bash
python scripts/prepare_femnist.py
```

## 代表性运行命令

```bash
python run.py --config configs/smoke_mnist_fedavg.yaml
python run.py --config configs/smoke_mnist_labelflip.yaml
python run.py --config configs/smoke_femnist_dtg.yaml
python scripts/launch_experiments.py --manifest manifests/trend_baselines_quick.yaml --max_workers 1
```

## 文档入口

- `docs/README.md`：文档导航
- `docs/03_windows/WINDOWS_FRIENDLY_GUIDE_CN.md`：Windows 中文说明
- `docs/02_experiments/EXECUTION_ROADMAP_CN.md`：实验执行顺序
- `docs/05_policy/baseline_fidelity_policy.md`：基线保真度边界

## 直接发布到 GitHub

```bash
git init
git branch -M main
git add .
git commit -m "Initial public release v18"
git remote add origin <你的 GitHub 仓库地址>
git push -u origin main
```

## 引用与许可证

- 仓库已包含 `CITATION.cff`
- 许可证为 `MIT`
- 投稿时建议同时引用论文与对应的软件版本
