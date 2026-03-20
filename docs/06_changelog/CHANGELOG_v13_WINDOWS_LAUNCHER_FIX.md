# v13 Windows launcher fix

This patch fixes the Windows click-to-run entry points for the project.

## What was fixed

1. The PowerShell entry script is now saved with UTF-8 BOM and only uses ASCII syntax/messages to avoid PowerShell 5.1 parsing failures caused by UTF-8 without BOM.
2. All Windows `.bat` launchers are re-saved as UTF-8 BOM and switch to `chcp 65001`, which fixes the garbled menu text when opened from Explorer or Windows Terminal.
3. CPU launchers now target the user's existing `dtgblockfl` environment by default, while GPU launchers target `dtgblockfl_gpu`.
4. A hierarchical menu was added so the user can directly choose CPU/GPU quick tests, trend experiments, and paper-oriented experiment manifests.
5. New one-click wrappers were added for `paper_main.yaml`, `paper_baselines_mnist.yaml`, `paper_strict_backdoor_v13.yaml`, `paper_ablation_v13.yaml`, `paper_accountability_v13.yaml`, and `paper_full_v13.yaml`.

## Recommended Windows order

1. `WIN_00_菜单.bat`
2. Environment and doctor -> CPU doctor / GPU doctor
3. Quick tests -> smoke / MNIST quick
4. Trend experiments -> baseline / attack / CIFAR
5. Paper experiments -> run the manifest you need
