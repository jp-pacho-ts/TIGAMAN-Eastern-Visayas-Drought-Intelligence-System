# Integrating trained models

TIGAMAN serves predictions through the existing `PredictionProvider` contract.
A future artifact-backed implementation of `SklearnPredictionProvider` can
supply the same `PredictionResult` used by the mock provider. The decision tree
predicts a drought class. The kNN regressor predicts SPI-3, which the service
maps to a class using `packages/contracts/drought-classes.json`. The agreement
field records whether the classes match.

## Artifact bundle

Place the reviewed bundle in a local directory on the API host and set
`MODEL_ARTIFACT_DIR` in the root `.env`. Prefer an absolute path so that changing
the API working directory does not change the resolved location.

| File | Contents |
|---|---|
| `decision_tree_classifier.joblib` | Fitted decision-tree classifier and its fitted preprocessing pipeline. |
| `knn_regressor.joblib` | Fitted kNN regressor and its fitted preprocessing pipeline, including any scaling used during training. |
| `model_metadata.json` | Model identifiers and versions, scikit-learn version, ordered input schema, preprocessing and training provenance, and a SHA-256 digest for each bundle file other than the manifest itself. |
| `inference_sample.json` | Fixed input examples with province, observation month, cutoff, and feature values. |
| `inference_expected.json` | Expected classifier classes and regressor SPI-3 values produced by those exact fitted artifacts for the input examples. |
| `spi3_parameters.json` | Per-province SPI-3 calibration parameters (fitted distribution and reference period) used to compute SPI-3 features at serving time exactly as in training. |
| `requirements-ml.txt` | Pinned training environment (scikit-learn, pandas, NumPy, joblib versions). The future Sklearn provider must refuse artifacts whose scikit-learn version differs from the installed one. |
| `model_evaluation.json` | Optional measured results from held-out data and their evaluation provenance. |

The two joblib filenames are proposed. Plan §9 specifies the metadata and
inference fixture names and refers to the research brief §19 for the expected
feature schema. Confirm the model filenames and final feature schema with
the training handoff.

TODO for the artifact-backed loader. Validate the approved manifest and compare
all listed SHA-256 digests against the actual file bytes before deserialization.
Check that the installed scikit-learn version and expected feature schema match
the training manifest. Reject missing files, digest mismatches, incompatible
versions and incompatible schemas. A checksum authenticates a file only
relative to a manifest obtained from a trusted source.

The operator installs artifacts from a trusted training run using the local
filesystem. There is no model upload endpoint. Joblib uses pickle-based
deserialization, which can execute code embedded in a malicious artifact.

## Training and serving features

The provisional inputs for an observation month `t` come from fields already
available to the API.

| Input | Meaning |
|---|---|
| `province_code` | Stable province identifier. If used by the model, encode it with the fitted training encoder. |
| `spi3` | Observed three-month SPI through observation month `t`. |
| `rainfall_mm` | Observed precipitation total in millimeters for month `t`, if used by the trained model. |
| `oni` | Oceanic Niño Index joined to month `t`. Its availability must satisfy the prediction cutoff. |

The target month is `t + 1`. The research handoff must specify the ordered
columns for each model, their types, units, lags, categorical encodings,
missing-value behavior, and any transformations. Serving must build the
same features as training and apply the same fitted preprocessing. Use only
values available by the recorded cutoff in both paths. Preserve nulls according
to the trained pipeline's rule, and keep any synthetic inputs and outputs
explicitly labeled.

Run `inference_sample.json` through the same feature builder and fitted models
that serving uses. Compare the output to `inference_expected.json` using exact
class equality and a documented numeric tolerance for SPI-3. Validate the
derived class, agreement and forecast month too. Produce the expected values
from the training run and keep both fixtures versioned with the bundle.

## Provider and model registration

1. Record one `model_versions` row for each trained artifact through the
   application's SQLAlchemy model. Use stable model names
   `decision_tree_classifier` and `knn_regressor`, algorithms `decision_tree`
   and `knn`, and the version IDs from the manifest. The unique key is
   `(model_name, version)`. Store the artifact digest, feature schema version,
   runtime version and training provenance in `metadata`.
2. Set status to `registered` when recording the bundle. Once the artifact
   checks and inference contract test pass and both models are ready for
   serving, mark the pair `active`. Preserve historic rows referenced by
   predictions and mark superseded versions `retired` when appropriate.
   Future sklearn predictions must reference the exact decision-tree and kNN
   rows used to generate them.
3. Set `PREDICTION_PROVIDER=sklearn` in the root `.env` and restart the API.
   Check `GET /api/v1/models/status`. The current sklearn provider is a stub,
   so it stays `unavailable` even with files present. Prediction generation
   returns HTTP 503 with `PROVIDER_UNAVAILABLE` when sklearn is unavailable.
   There is never a fallback to mock.

## Evaluation endpoint

Today `GET /api/v1/models/evaluation` returns `data.status = "unavailable"`
and null `decision_tree` and `knn` fields.

**TODO for implementation.** Once a valid local `model_evaluation.json` is
available for the served versions, propose returning the existing response
envelope with these fields under `data`.

| Field | Proposed content |
|---|---|
| `status` | `available` for a validated evaluation artifact. |
| `decision_tree` | Model version, evaluated sample count, accuracy, macro F1, and confusion matrix with class labels in contract order. |
| `knn` | Model version, evaluated sample count, MAE and RMSE in SPI-3 units, and R² where defined. |
| `evaluation` | Dataset provenance, evaluation period, holdout definition, and the artifact timestamp. |

Use the standard response metadata, including evaluation provenance and the
synthetic flag. Keep the current unavailable shape when measured results are
missing or cannot be validated. Adding the available shape requires OpenAPI
review and regeneration.

