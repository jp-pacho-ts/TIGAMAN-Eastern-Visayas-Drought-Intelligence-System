# ml/ — agent rules

The repository `AGENTS.md` applies. In addition:

- Owner of `ml/**`: Claude Code (ML pipeline). Other agents propose changes through the handover.
- Never fabricate observations, SPI values, metrics, confusion matrices, model files, test results or citations.
  Every number in a report must come from a notebook run; reports are written by code.
- Never train or evaluate on synthetic or demo data.
- No temporal leakage: SPI calibration 1981–2010 only; selection uses target months up to 2020; the 2021–2025
  test months are scored once in notebook 08.
- Do not commit raw or processed data, models or exports (the repository is public). See `ml/.gitignore`.
- Edit notebooks through `notebooks/src/*.py` and regenerate with `python notebooks/build_notebooks.py`.
- Material method changes (periods, calibration, targets, features) need the project owner's approval and a
  note in `docs/`.
