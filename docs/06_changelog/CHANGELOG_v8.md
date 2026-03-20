# CHANGELOG v8

## 修复 1：批处理第一步报错
- win_entry.ps1 改成 ASCII 函数名，避免 PowerShell 识别异常
- 所有 .bat 改成显式参数调用：`-Action ... -EnvName ...`
- 增加 `-NoProfile`，减少本机 PowerShell 环境干扰

## 修复 2：GPU 模式不清晰
- CPU / GPU 环境彻底拆分：`dtgblockfl_cpu` / `dtgblockfl_gpu`
- 新增 GPU 体检脚本：`WIN_00C_检查GPU可用性.bat`
- doctor.py 现在会输出 torch.version.cuda / cuda_available / device_count / GPU 名称
- 新增 GPU 版快速测试和 baseline 趋势实验入口
- launch_experiments.py 支持通过环境变量强制覆盖 device
