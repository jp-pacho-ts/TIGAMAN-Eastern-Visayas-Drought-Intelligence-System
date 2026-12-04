# Integrating trained models

TIGAMAN serves predictions through the `PredictionProvider` contract. Two
implementations exist:

- `MockPredictionProvider` produces deterministic demonstration outputs, marked
  `is_synthetic=true`. Tests and E2E always use it.
- `SklearnPredictionProvider` (`services/api/app/predictions/__init__.py`)
  serves the trained Decision Tree classifier and KNN regressor from a reviewed
  artifact bundle, marked `is_synthetic=false`.

The Decision Tree predicts a drought class. The KNN regressor predicts SPI-3,
and the API derives its class from `packages/contracts/drought-classes.json`.
`models_agree` records only whether the two classes match. It is not a
confidence measure.

## Installing the bundle

The bundle comes from the ML pipeline (`ml/`, notebook 09) as
`TIGAMAN_ML_Export.zip`. It holds trained models and data, so it is never
committed. `services/api/models/` is gitignored.

1. Extract the zip into `services/api/models/tigaman-v1/`. The directory must
   contain `model_metadata.json` at its top level.
2. Set these values in the root `.env`:

   ```
   PREDICTION_PROVIDER=sklearn
   MODEL_ARTIFACT_DIR=./models/tigaman-v1
   MODEL_PINNED_SHA256={"decision_tree_classifier.joblib":"<sha256>","knn_regressor.joblib":"<sha256>"}
   ```

   `MODEL_ARTIFACT_DIR` is resolved from the API working directory
   (`services/api`). Use an absolute path if the API runs from elsewhere.
3. Install the pinned ML runtime: `cd services/api && uv sync`. The versions in
   `pyproject.toml` must equal the bundle's `requirements-ml.txt`.
4. Load the data and predictions (next section), then restart the API.
5. Check `GET /api/v1/models/status`. It must report `sklearn` and `available`.

### Integrity checks

`app/predictions/model_bundle.py` is a vendored copy of
`ml/src/inference/predict.py`. Keep the two in sync. Before it deserialises any
joblib file, the loader:

- verifies every file against `artifact_checksums.json`;
- verifies the joblib files against `MODEL_PINNED_SHA256` when it is set. The
  checksum file ships inside the bundle, so only the pinned hashes in `.env`
  detect a swapped bundle. Take them from the reviewed training run, not from
  the bundle you are installing;
- refuses a scikit-learn major.minor version different from the training run;
- runs a self-test. It predicts `inference_sample.json` and compares the result
  with `inference_expected.json`. Any difference makes the provider
  `unavailable` with the reason. The API runs this check at boot and logs
  the result.

A failed check makes the provider `unavailable` with a reason. Prediction
generation then returns HTTP 503 `PROVIDER_UNAVAILABLE`. The API never falls
back to mock outputs.

Joblib uses pickle, which can execute code from a malicious file. There is no
upload endpoint, and there must never be one. Artifacts are installed only on
the API host's filesystem.

## Loading real data and predictions

```
cd services/api
DISABLE_SQLALCHEMY_CEXT=1 uv run python -m app.load_ml_data [--keep-demo]
```

The loader (`app/load_ml_data.py`) runs in one transaction. It:

1. reads `climate_with_spi3.csv` from the bundle and stores the monthly rainfall,
   SPI-3 and ONI values as non-synthetic rows. Rainfall is rounded to 2 decimals
   and SPI-3 to 3. The drought class is recomputed from the stored SPI-3, so the
   database check constraints hold;
2. sets `available_at` to the 20th of the following month for CHIRPS. For ONI
   it uses the first day of centre month + 2, the same rule as training;
3. registers `decision_tree_classifier` and `knn_regressor` in `model_versions`
   (algorithms `decision_tree` and `knn`) with the manifest versions and status
   `active`. It removes the seed's `unavailable` placeholder rows;
4. generates predictions for observation months from 2020-12 onward, which are
   forecasts from 2021-01. Earlier months were used to fit the models, so their
   predictions would be in-sample and are not stored.

Without `--keep-demo` it deletes the synthetic demo rows. `tigaman-seed`
restores them. Re-running the loader replaces the rows it wrote earlier.

## Serving features

`app/predictions/records.py: load_features` builds each model input from
non-synthetic database rows. It uses the same rules as
`ml/src/features/build.py`. For data month `t` and target month `t+1`:

| Feature | Source |
|---|---|
| `rainfall`, `rainfall_lag1`, `rainfall_lag2`, `rainfall_3month` | Rainfall of `t`, `t-1`, `t-2` and their sum |
| `spi3`, `spi3_lag1` | SPI-3 of `t` and `t-1` |
| `oni`, `oni_lag1` | Latest ONI with `available_at` on or before the first day of `t+1`, and the month before it. They must be consecutive months. |
| `month_sin`, `month_cos` | Sine and cosine of the target month |
| `province_id` | Province code, one-hot encoded inside the fitted pipeline |

If any input is missing, the function returns `None`, and the API answers 422.
It never fills in a value.

Because the database rounds stored values, predictions can differ from the
bundle's own outputs in the last decimal. For the 2026-11 forecasts, the
classes matched `inference_expected.json` exactly, and the KNN SPI-3 differed
by less than 0.001.

## Evaluation endpoint

`GET /api/v1/models/evaluation` returns `status: "available"` when the sklearn
provider is selected and its bundle loads. The metrics come unchanged from
`model_evaluation.json`, after its checksum is verified:

- Decision Tree classification metrics;
- KNN regression metrics, and the classification metrics of its derived class;
- the persistence and climatology baselines;
- the test period, the number of test rows and the agreement rate.

In every other case it returns the `unavailable` shape with null metrics.

## Tests

- `tests/test_predictions.py::test_sklearn_provider_matches_bundle_expected_outputs`
  runs `inference_sample.json` through the provider and compares the outputs
  with `inference_expected.json`. It is skipped when no local bundle exists.
- `tests/conftest.py` and `tests/e2e/support/env.ts` force the mock provider,
  so the dev `.env` cannot change test results.

## Monthly updates

`scripts\update-month.ps1` adds the new CHIRPS and ONI months and their
forecasts. It computes SPI-3 with the bundle's frozen calibration and does not
re-fit the models. `python -m app.load_ml_data --update FILE` is the database
step. See `ml/docs/MONTHLY_UPDATE.md`.
