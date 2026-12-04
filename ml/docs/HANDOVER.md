# ML handover for Codex (backend) and Orca

Status, numbers and versions are taken from the files named here. If a file does not exist yet, that stage has
not been run. Do not fill in values from memory.

## Stages

| stage | notebook | output that proves it ran |
|---|---|---|
| Acquisition | 01 | `reports/provenance.json`, `reports/chirps_structure.json` |
| Rainfall extraction | 02 | `reports/extraction_report.md` |
| ENSO and merge | 03 | `reports/preprocessing_report.md` |
| SPI-3 | 04 | `reports/spi3_validation_report.md`, `models/spi3_parameters.json` |
| Features and EDA | 05 | `reports/feature_dictionary.md`, `reports/eda/` |
| Decision Tree | 06 | `models/selection_decision_tree.json` |
| KNN | 07 | `models/selection_knn.json` |
| Evaluation | 08 | `reports/evaluation_report.md`, `evaluation/model_evaluation.json` |
| Export | 09 | `exports/TIGAMAN_ML_Export.zip` |

## Run of 2026-12-04 (all nine notebooks, code commit `a97de34`)

All numbers are copied from `ml/reports/*.md`, which the notebooks wrote.

- Data: 46 CHIRPS files, 1981-01 to 2026-10; 3,240 study province-months (nominal 3,240); no missing or invalid
  rainfall; coverage 1.0 for every province. ONI 1950-01 to 2026-09.
- SPI-3: calibration-period mean ≈ 0 and sd 1.00 per province; KS p < 0.05 in 0 of 72 province-months;
  `climate-indices` cross-check r = 1.000, mean |diff| ≤ 0.001, class agreement 1.0.
- Final fit: 2,856 rows, target months 1981-05 to 2020-12.
- Decision Tree: entropy, max_depth 10, min_samples_split 10, min_samples_leaf 1, class_weight None (122 leaves).
- KNN: k = 9, distance weights, manhattan, province one-hot.
- Test (2021-01 to 2025-12, 360 rows; 346 no drought, 13 moderate, 1 severe, 0 extreme):

| model | macro-F1 | drought recall | RMSE |
|---|---|---|---|
| Decision Tree (ENSO) | 0.407 | 0.786 | — |
| KNN (ENSO) | 0.396 | 0.857 | 0.492 |
| Persistence | 0.360 | 0.429 | 0.581 |
| Climatology | 0.245 | 0 | 1.075 |

Reading the results:
- The test period has only 14 drought rows, so severe and extreme classes cannot be evaluated on it. Macro-F1
  averages over all four classes, including extreme with zero support, which caps it. The 2016–2020 validation
  results in `selection_decision_tree.json` (58 drought rows) are the better view of drought-class skill.
- The Decision Tree overfits: train macro-F1 0.80 vs cross-validation 0.32.
- ENSO ablation is mixed: Decision Tree macro-F1 +0.061 with ENSO but drought recall 0.79 vs 0.86 without;
  KNN test RMSE 0.035 lower with ENSO, but cross-validation RMSE was lower without it (0.550 vs 0.579).
  Report as inconclusive. No significance test was run.
- Both models beat persistence and climatology on the test period.

## Where to find each handover item

- Sources, versions, checksums: `model_metadata.json → datasets`, `reports/provenance.json`, `DATA_SOURCES.md`
- Dataset size and missing data: `reports/preprocessing_report.md`, `reports/extraction_report.md`
- SPI calibration: `SPI3_METHODOLOGY.md`, `spi3_parameters.json` (1981–2010, gamma, frozen)
- Feature schema: `feature_schema.json`, `FEATURE_ENGINEERING.md`
- Periods and hyperparameters: `model_metadata.json → periods_by_target_month, models.*.hyperparameters`
- Test results, baselines, ENSO ablation: `evaluation_report.md`, `model_evaluation.json`
- Sample inputs and outputs: `inference_sample.json`, `inference_expected.json`
- Integration steps: `ML_INTEGRATION.md`
- Limitations: `LIMITATIONS.md`, `model_metadata.json → limitations`

## Backend integration (done 2026-12-04)

The API serves the bundle. `docs/ML_INTEGRATION.md` has the install steps, the loader and the checks.

1. Done: bundle path and pinned hashes in API settings (`MODEL_ARTIFACT_DIR`, `MODEL_PINNED_SHA256`, in `.env` only).
2. Done: `SklearnPredictionProvider` uses a vendored copy of `src/inference/predict.py`
   (`services/api/app/predictions/model_bundle.py`). Its outputs have `is_synthetic=false`.
3. Done: feature rows are built from stored climate data (`load_features`). Not done: SPI-3 for months after
   2026-10 with the frozen parameters. For new months, rerun the pipeline and reload the bundle.
4. Changed: there is no startup check. An API test runs `inference_sample.json` and compares the result with
   `inference_expected.json`.
5. Done: the Evaluation page shows the values from `model_evaluation.json` unchanged.

Colab does not need to stay running. The API loads the files locally.

## Blockers

- The pipeline runs on Google Colab. Earlier, Windows Application Control blocked numpy's compiled DLLs on the
  development PC. numpy now loads there for the API's inference.
- CHIRPS v3.0 licence and citation text must be copied from the file metadata after notebook 01.
