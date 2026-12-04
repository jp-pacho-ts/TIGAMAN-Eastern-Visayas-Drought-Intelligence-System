# %% [markdown]
# # 09 — Model export and inference verification
#
# **Purpose.** Package the fitted pipelines with metadata, feature schema, frozen SPI parameters, evaluation
# results and checksums; reload the exported files through the inference module and confirm the predictions
# are identical; produce `inference_sample.json` / `inference_expected.json` from real feature rows; build
# `TIGAMAN_ML_Export.zip`.
#
# **Inputs.** Outputs of notebooks 04–08. **Outputs.** `exports/TIGAMAN_ML_Export/` and `exports/TIGAMAN_ML_Export.zip`.

# %% SETUP

# %%
import hashlib
import json
import platform
import shutil
from datetime import datetime, timezone
from importlib.metadata import version

import joblib  # loads only this project's own artifacts from notebooks 06–07
import numpy as np
import pandas as pd
import sklearn
from src.config import CONTRACT_PATH, PROVINCE_NAMES
from src.features.build import FEATURES, NUMERIC_FEATURES
from src.inference import predict as inf

OUT = path("exports", "TIGAMAN_ML_Export", "x").parent
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
ev = json.loads(path("evaluation", "model_evaluation.json").read_text())
sel_dt, sel_knn = ev["selection"]["decision_tree"]["with_enso"], ev["selection"]["knn"]["with_enso"]
assert sel_dt["features"] == FEATURES and sel_knn["features"] == FEATURES, "exported models must use the full feature set"
for f in ("decision_tree_classifier.joblib", "knn_regressor.joblib", "spi3_parameters.json"):
    src = path("models", f)
    assert src.exists() and src.stat().st_size > 0, f"missing or empty {f}"
    shutil.copy2(src, OUT / f)
shutil.copy2(path("evaluation", "test_predictions.csv"), OUT / "test_predictions.csv")
shutil.copy2(path("evaluation", "model_evaluation.json"), OUT / "model_evaluation.json")
for f in ("climate_with_spi3.csv", "tigaman_ml_dataset.csv"):
    shutil.copy2(path("data", "processed", f), OUT / f)
shutil.copy2(ML / "src" / "inference" / "predict.py", OUT / "tigaman_inference.py")
for f in ("ML_INTEGRATION.md", "HANDOVER.md"):
    shutil.copy2(ML / "docs" / f, OUT / f)
shutil.copytree(path("reports", "figures", "x").parent, OUT / "figures")
shutil.copy2(path("reports", "evaluation_report.md"), OUT / "evaluation_report.md")

# %%
spi_doc = json.loads(path("models", "spi3_parameters.json").read_text())
prov_log = json.loads(path("reports", "provenance.json").read_text())
ds = pd.read_csv(path("data", "processed", "tigaman_ml_dataset.csv"), parse_dates=["date", "target_date", "issue_date", "data_cutoff"])
dev = ds[ds.usable & ds.split.isin(["train", "validation"])]
trained_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
VERSION = f"1.0.0+{trained_at[:10].replace('-', '')}"
UNITS = {"rainfall": "mm", "rainfall_lag1": "mm", "rainfall_lag2": "mm", "rainfall_3month": "mm", "oni": "degC",
         "oni_lag1": "degC", "spi3": "SPI", "spi3_lag1": "SPI", "month_sin": "1", "month_cos": "1", "province_id": "category"}
schema = {"names": FEATURES, "dtypes": {f: ("string" if f == "province_id" else "float64") for f in FEATURES}, "units": UNITS,
          "order_matters": False, "notes": "Pass a mapping per row; columns are selected by name."}
meta = {
    "schema_version": 1, "system": "TIGAMAN", "version": VERSION, "trained_at": trained_at, "code_commit": CODE_COMMIT,
    "forecast_horizon": "1 month (retrospective next-month prediction; see limitations)",
    "targets": {"decision_tree": "drought class of SPI-3 in month t+1", "knn": "SPI-3 value of month t+1"},
    "periods_by_target_month": {"final_fit": [f"{dev.target_date.min():%Y-%m}", f"{dev.target_date.max():%Y-%m}"],
                                "validation_folds_years": CONFIG["cv_validation_years"], "test": ev["test_period"]},
    "spi_calibration_period": spi_doc["calibration_period"],
    "features": schema, "provinces": PROVINCE_NAMES,
    "drought_classes": json.loads(CONTRACT_PATH.read_text())["classes"],
    "models": {
        "decision_tree": {"name": "TIGAMAN Decision Tree drought class", "algorithm": "sklearn.tree.DecisionTreeClassifier",
                          "version": f"dt-{VERSION}", "file": "decision_tree_classifier.joblib",
                          "preprocessing": "OneHotEncoder(province_id, fixed categories) + passthrough numeric",
                          "hyperparameters": sel_dt["best_params"], "selection_metric": "macro-F1 (expanding-window CV)",
                          "test": ev["with_enso"]["decision_tree"]},
        "knn": {"name": "TIGAMAN KNN SPI-3 regression", "algorithm": "sklearn.neighbors.KNeighborsRegressor",
                "version": f"knn-{VERSION}", "file": "knn_regressor.joblib",
                "preprocessing": "StandardScaler(numeric) + province encoding per hyperparameters",
                "hyperparameters": sel_knn["best_params"], "selection_metric": "RMSE (expanding-window CV)",
                "training_target_range": sel_knn["training_target_range"],
                "test": {"regression": ev["with_enso"]["knn_regression"], "derived_class": ev["with_enso"]["knn_derived_class"]}},
    },
    "baselines_test": ev["baselines"],
    "runtime": {"python": platform.python_version(), "scikit_learn": sklearn.__version__, "numpy": np.__version__,
                "pandas": pd.__version__, "joblib": joblib.__version__},
    "datasets": [{k: r.get(k) for k in ("dataset", "file", "url", "sha256", "last_modified", "downloaded_at")}
                 for r in prov_log if not r["file"].endswith(".nc")] +
                [{"dataset": "CHIRPS v3.0 monthly global", "files": sum(r["file"].endswith(".nc") for r in prov_log),
                  "details": "reports/provenance.json"}],
    "limitations": [
        "Retrospective next-month prediction: CHIRPS for month t is released ~3 weeks into t+1.",
        "ONI is the current revised series; values as first published may differ.",
        "KNN cannot predict SPI-3 outside its training target range.",
        "Model agreement is descriptive, not a calibrated confidence.",
        "Severe and extreme classes are rare; per-class metrics on them rest on few test cases.",
    ],
    "is_synthetic": False,
}
(OUT / "model_metadata.json").write_text(json.dumps(meta, indent=2, default=str))
(OUT / "feature_schema.json").write_text(json.dumps(schema, indent=2))
pins = ["numpy", "pandas", "scikit-learn", "scipy", "joblib"]
(OUT / "requirements-ml.txt").write_text("\n".join(f"{p}=={version(p)}" for p in pins) + "\n")

# %% [markdown]
# ## Checksums, reload and verify

# %%
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "artifact_checksums.json")
(OUT / "artifact_checksums.json").write_text(json.dumps(
    {"algorithm": "sha256", "files": {str(p.relative_to(OUT)).replace("\\", "/"): sha(p) for p in files}}, indent=2))

bundle = inf.load(OUT)  # verifies checksums and scikit-learn version
orig_dt, orig_knn = joblib.load(path("models", "decision_tree_classifier.joblib")), joblib.load(path("models", "knn_regressor.joblib"))
test = ds[ds.usable & (ds.split == "test")]
assert (bundle["models"]["decision_tree"].predict(test[FEATURES]) == orig_dt.predict(test[FEATURES])).all()
assert np.allclose(bundle["models"]["knn"].predict(test[FEATURES]), orig_knn.predict(test[FEATURES]), atol=0, rtol=0)
print("reloaded pipelines reproduce the original predictions exactly")

# %%
latest = ds[ds.inference_row]
latest = latest[latest.date == latest.date.max()]
sample = [{**{f: (r[f] if f == "province_id" else float(r[f])) for f in FEATURES},
           "forecast_month": f"{r.target_date:%Y-%m}", "data_cutoff": f"{r.data_cutoff:%Y-%m-%d}"} for _, r in latest.iterrows()]
expected = inf.predict(bundle, sample, issued_at=trained_at)
(OUT / "inference_sample.json").write_text(json.dumps(sample, indent=2))
(OUT / "inference_expected.json").write_text(json.dumps(expected, indent=2))
pd.DataFrame(expected)

# %%
# Negative checks: each must raise, never fall back to a mock prediction.
bad = [{**sample[0], "province_id": "PH-XXX"}, {**sample[0], "oni": float("nan")},
       {k: v for k, v in sample[0].items() if k != "spi3"}]
for b in bad:
    try:
        inf.predict(bundle, [b]); raise AssertionError("accepted bad input")
    except inf.InputError as e:
        print("rejected:", e)
tampered = OUT.parent / "tampered"
shutil.copytree(OUT, tampered, dirs_exist_ok=True)
with open(tampered / "knn_regressor.joblib", "ab") as f:
    f.write(b"x")
try:
    inf.load(tampered); raise AssertionError("loaded a modified model")
except inf.ArtifactError as e:
    print("rejected:", e)
shutil.rmtree(tampered)

# %%
# checksums were written before these two files existed: rewrite to cover them
files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "artifact_checksums.json")
(OUT / "artifact_checksums.json").write_text(json.dumps(
    {"algorithm": "sha256", "files": {str(p.relative_to(OUT)).replace("\\", "/"): sha(p) for p in files}}, indent=2))
inf.load(OUT)
zip_path = shutil.make_archive(str(OUT), "zip", OUT)
print(zip_path, round(Path(zip_path).stat().st_size / 1e6, 1), "MB")
# Download: Files panel → exports/TIGAMAN_ML_Export.zip, or google.colab.files.download(zip_path)
