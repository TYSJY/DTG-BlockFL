# GitHub Public Release Checklist v18

Before pushing the repository publicly, verify the following:

- license is MIT and matches `CITATION.cff`
- no personal machine path remains in launcher scripts
- `outputs/` contains no local run outputs
- `data/raw/` and `data/processed/` contain no private or large files
- `README.md` and `README_CN.md` describe the public scope clearly
- Windows entry script works with Conda auto-detection or `DTG_CONDA_HOME`
- historical manifest names are kept only for compatibility, not version signaling
- create a Git tag and GitHub Release after the first public push
