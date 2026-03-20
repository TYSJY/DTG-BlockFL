# v13 Windows launcher fix v2

- Fixed double-click launcher not finding conda outside Anaconda Prompt by adding common-path discovery and optional `DTG_CONDA_HOME`.
- Removed BOM from `.bat` files so `@echo off` works normally and the menu no longer prints every `echo` command.
- Simplified menu return flow to avoid extra duplicate pauses after each submenu action.
