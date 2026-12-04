# Integrating the trained models into the TIGAMAN API

Read with the repository's `docs/ML_INTEGRATION.md` (owned by the backend). This file describes what the ML
bundle provides.

## Bundle (`TIGAMAN_ML_Export.zip`)

| file | purpose |
|---|---|
| `decision_tree_classifier.joblib` | fitted sklearn Pipeline → drought class 0–3 |
| `knn_regressor.joblib` | fitted sklearn Pipeline → SPI-3 value |
| `model_metadata.json` | versions, periods, hyperparameters, feature schema, classes, runtime versions, limitations |
| `feature_schema.json` | feature names, dtypes, units |
| `spi3_parameters.json` | frozen gamma parameters per province × month (to compute SPI-3 for new months) |
| `model_evaluation.json`, `evaluation_report.md`, `figures/` | test results and baselines |
| `test_predictions.csv` | every test-row prediction |
| `inference_sample.json`, `inference_expected.json` | real feature rows and the exact output they must produce |
| `tigaman_inference.py` | standalone loader and predictor |
| `requirements-ml.txt` | pinned runtime (numpy, pandas, scikit-learn, scipy, joblib) |
| `artifact_checksums.json` | SHA-256 of every file |

## Use

```python
import tigaman_inference as ti
bundle = ti.load("/srv/tigaman/models", pinned_sha256={
    "decision_tree_classifier.joblib": "<hash from the reviewed bundle>",
    "knn_regressor.joblib": "<hash from the reviewed bundle>",
})
rows = ti.predict(bundle, [feature_record])  # list of dicts, one per province
```

Each output has: `province_id, province, forecast_month, issued_at, data_cutoff, decision_tree_class,
decision_tree_severity, knn_predicted_spi3, knn_derived_class, knn_severity, models_agree,
decision_tree_model_version, knn_model_version, prediction_provider, is_synthetic`.

## Rules for the API

- **Trust.** Joblib can execute code when it loads a file. Load only the reviewed bundle from a server path, with
  hashes pinned in server config. Never accept model uploads through the web app.
- **Versions.** `load` refuses a bundle built with a different scikit-learn major.minor version. Install
  `requirements-ml.txt` in the API environment.
- **No silent fallback.** `ArtifactError` (missing or changed files, wrong version) and `InputError` (missing
  feature, unknown province, non-finite value) must surface as errors. Do not substitute mock predictions.
- **Features for a new month** are built the same way as in `src/features/build.py`: rainfall of *t*, *t−1*,
  *t−2*; their 3-month total; SPI-3 of *t* and *t−1* using `spi3_parameters.json`; the latest ONI published by
  the first day of *t+1* and the one before it; sin/cos of the target month; and the province id.
- **Classes** come from `packages/contracts/drought-classes.json` (copied into the metadata). Agreement is
  descriptive and is not a confidence.
- **Verification.** After deployment, run `predict(bundle, inference_sample)` and compare it with
  `inference_expected.json` (ignore `issued_at`).
