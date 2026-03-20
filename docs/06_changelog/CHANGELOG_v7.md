# CHANGELOG v7  

## 新增
- 新增 `scripts/win_entry.ps1`，统一封装 Windows 下的 conda 环境调用
- 新增一套 root 目录下的中文批处理入口（`WIN_00_菜单.bat` 等）
- 新增“一键给最新运行自动画图”入口
- 新增“一键打开 outputs 目录”入口

## 改进
- `scripts/setup_env.ps1` 改为使用 `conda run -n` 执行 pip 安装，避免脚本里 `conda activate` 失效
- 默认在 Windows 执行入口里设置 `OMP_NUM_THREADS=1` 和 `MKL_NUM_THREADS=1`
- 更适合 Windows 新手按顺序执行：先 CPU，再 doctor，再 smoke，再 quick trend

## 定位
- 主要让 DTG 主方法先跑通并做出大部分趋势性实验
