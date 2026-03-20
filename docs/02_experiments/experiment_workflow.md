# Experiment Workflow

A typical workflow is:

1. create a CPU or CUDA environment
2. run `scripts/doctor.py`
3. run `scripts/validate_project.py`
4. start with a smoke configuration
5. run representative configs or manifest-based batches
6. summarize outputs with `scripts/summarize_results.py` and `scripts/summarize_registry.py`
7. generate plots with `scripts/plot_metrics.py` or `scripts/plot_compare.py`

## Recommended progression

- sanity first: smoke configs
- then baseline trends
- then attack trends
- then CIFAR or stronger backdoor subsets
- then ablation and sensitivity analysis

This order reduces early debugging burden and keeps experiment interpretation incremental.
