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

## Backend work (Codex, `services/api/**`)

1. Add the bundle path and pinned hashes to API settings (`MODEL_ARTIFACT_DIR`, never committed to git).
2. Implement `SklearnPredictionProvider` with `tigaman_inference.load` and `predict`; keep the existing
   `PredictionProvider` contract and set `is_synthetic=false` on its outputs.
3. Build feature rows from stored climate data with the rules in `ML_INTEGRATION.md`; compute SPI-3 for new
   months with the frozen parameters.
4. Add a startup check: `predict(inference_sample)` equals `inference_expected.json`.
5. Serve the evaluation numbers to the web app's Evaluation page from `model_evaluation.json`, unchanged.

Colab does not need to stay running; the API loads the files locally.

## Blockers

- The pipeline cannot run on the development PC: Windows Application Control blocks numpy's compiled DLLs.
  It runs on Google Colab.
- CHIRPS v3.0 licence and citation text must be copied from the file metadata after notebook 01.
