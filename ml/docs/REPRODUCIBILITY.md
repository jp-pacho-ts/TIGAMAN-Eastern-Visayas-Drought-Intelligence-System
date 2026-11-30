# Reproducibility

## Run order (Google Colab)

1. Open each notebook from GitHub in Colab: `File → Open notebook → GitHub`, repository
   `jp-pacho-ts/TIGAMAN-Eastern-Visayas-Drought-Intelligence-System`, branch `ml/pipeline`, folder `ml/notebooks/`.
2. Run them in order, 01 → 09, each with `Runtime → Run all`. The first cell mounts Google Drive, clones the code
   at the branch head, installs `ml/requirements.txt` and prints the commit hash.
3. Data, models and reports are written to `MyDrive/tigaman-ml/`. Each notebook reads only files saved by
   earlier notebooks, so a restarted runtime only needs the setup cell again.

| notebook | approx. runtime | needs |
|---|---|---|
| 01 Data acquisition | 30–90 min (≈ 8 GB download, one file at a time) | internet |
| 02 Rainfall extraction | < 5 min | 01 |
| 03 Preprocessing | < 1 min | 01, 02 |
| 04 SPI-3 | 1–3 min | 03 |
| 05 Features and EDA | < 2 min | 03, 04 |
| 06 Decision Tree | ~5–15 min (180 settings × 5 folds × 2 feature sets) | 05 |
| 07 KNN | ~2–10 min | 05 |
| 08 Evaluation | < 1 min | 06, 07 |
| 09 Export | < 1 min | 04–08 |

## Determinism

- `seed = 42` for the Decision Tree; KNN and the data steps are deterministic.
- The code commit is printed by every notebook and stored in the model metadata.
- The exact library versions are written to `reports/environment_01.txt` (full `pip freeze`) and
  `requirements-ml.txt` (inference runtime).
- Raw downloads are checksummed in `reports/provenance.json`. A later re-download may differ if the providers revise
  their data; compare checksums to know.

## Tests

`python -m pytest -q tests` (from `ml/`) runs at the start of notebook 01. The tests use small hand-made inputs
and cover class boundaries, SPI calibration, ONI season mapping and availability, lag and target construction,
partition checks and inference input validation.

## Editing notebooks

The `.ipynb` files are generated. Edit `notebooks/src/NN_*.py` and run `python notebooks/build_notebooks.py`
(standard library only).
