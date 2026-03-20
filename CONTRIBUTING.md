# Contributing

Thank you for your interest in improving DTG-BlockFL. This repository is organized as a research-oriented experimental framework, so contributions should preserve reproducibility, clarity, and cross-platform usability.

## Preferred contribution scope

We welcome contributions in four broad areas:
- bug fixes that improve runnability or cross-platform stability
- new dataset, attack, baseline, or evaluation integrations
- documentation improvements, especially for setup and experiment interpretation
- result summarization, visualization, and reproducibility tooling

## Before opening a pull request

Please make sure you have done the following where applicable:
1. run `python scripts/doctor.py`
2. run `python scripts/validate_project.py`
3. verify at least one smoke or quick configuration still runs
4. update documentation when your change affects setup, config semantics, or outputs
5. keep naming consistent with the existing repository structure

## Coding guidelines

- Prefer small, reviewable commits.
- Preserve YAML compatibility for existing configs whenever possible.
- Do not silently change metric semantics.
- Keep Windows execution paths in mind when modifying launcher or environment scripts.
- When adding a new experiment family, include both config-level and manifest-level examples if practical.

## Pull request checklist

A strong pull request should answer these questions clearly:
- What problem does this change solve?
- Which files are affected?
- Does it change experimental meaning, or only engineering behavior?
- How can someone reproduce the updated behavior?

## Documentation expectations

If your change touches repository structure or experiment workflow, please update one or more of the following:
- `README.md`
- `docs/01_project/PROJECT_OVERVIEW_CN.md`
- `docs/01_project/CODEBASE_GUIDE_CN.md`
- `docs/02_experiments/EXPERIMENT_PORTFOLIO_CN.md`
- `docs/README.md`

## Discussion first for large changes

For substantial additions such as new defense families, new audit backends, or major refactors of the FL loop, please open an issue or discussion first so design intent and compatibility can be aligned before implementation.
