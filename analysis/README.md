# Analysis

This folder contains notebooks used for analysis during the thesis work.

Current notebook:

```text
ml_methods_analysis.ipynb
```

## Purpose

Use this folder for exploratory analysis, checks, and plots that are not part of the main application runtime.

Typical analysis tasks:

- inspect extracted ML methods
- check article coverage
- compare method counts
- inspect classification output
- create figures for the thesis

## Running Notebooks

From the repository root:

```bash
cd analysis
python -m venv .venv
source .venv/bin/activate
pip install jupyter pandas matplotlib seaborn
jupyter notebook
```

If a notebook depends on project-specific packages, install the relevant requirements file from the matching folder.

For example:

```bash
pip install -r ../article-retrieval/requirements.txt
```

## Notes

- Keep notebooks readable and restartable.
- Prefer relative paths from the repository root.
- Save important generated figures in a clearly named folder.
- If a notebook becomes part of the main workflow, move the logic into a script or pipeline stage.
