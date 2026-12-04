"""Vendored copy of ml/src/inference/predict.py (TIGAMAN ML bundle loader). Keep in sync with that file."""

"""TIGAMAN inference. Self-contained: needs pandas, numpy, scikit-learn, joblib and the artifact folder only.

Joblib runs code when it loads a file, so only load artifacts whose SHA-256 matches artifact_checksums.json
shipped with the reviewed bundle. Never load uploaded or unreviewed .joblib files.
The checksum file sits next to the models, so it only detects corruption or accidental swaps; to detect
tampering, the API should pin the reviewed hashes in its own config and pass them as `pinned_sha256`.
"""

import hashlib
import json
import math
from datetime import UTC, datetime
from pathlib import Path

import joblib
import pandas as pd
import sklearn

MODEL_FILES = {
    "decision_tree": "decision_tree_classifier.joblib",
    "knn": "knn_regressor.joblib",
}
PROVIDER = "sklearn-artifacts"


class ArtifactError(RuntimeError):
    """Model files missing, altered, or built for an incompatible runtime."""


class InputError(ValueError):
    """A feature record that the models cannot score."""


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _major_minor(version: str) -> tuple:
    return tuple(int(x) for x in version.split(".")[:2])


def load(artifact_dir, pinned_sha256: dict | None = None) -> dict:
    d = Path(artifact_dir)
    try:
        meta = json.loads((d / "model_metadata.json").read_text(encoding="utf-8"))
        sums = json.loads((d / "artifact_checksums.json").read_text(encoding="utf-8"))[
            "files"
        ]
    except FileNotFoundError as e:
        raise ArtifactError(f"missing {e.filename}") from e
    if meta.get("system") != "TIGAMAN" or meta.get("schema_version") != 1:
        raise ArtifactError("model_metadata.json is not a TIGAMAN v1 bundle")
    trained = meta["runtime"]["scikit_learn"]
    if _major_minor(trained) != _major_minor(sklearn.__version__):
        raise ArtifactError(
            f"models built with scikit-learn {trained}, runtime has {sklearn.__version__}"
        )
    models = {}
    for key, name in MODEL_FILES.items():
        f = d / name
        if not f.exists():
            raise ArtifactError(f"missing {name}")
        digest = _sha256(f)
        if name not in sums or digest != sums[name]:
            raise ArtifactError(f"{name} does not match artifact_checksums.json")
        # The bundle's own checksum file ships with the bundle; only a pin from the API config detects a swapped bundle.
        if pinned_sha256 and name in pinned_sha256 and digest != pinned_sha256[name]:
            raise ArtifactError(
                f"{name} does not match its pinned SHA-256 (MODEL_PINNED_SHA256)"
            )
        models[key] = joblib.load(f)
    return {"meta": meta, "models": models}


def classify(spi: float, classes: list[dict]):
    if spi is None or not math.isfinite(spi):
        return None
    for c in classes:
        lo, hi = c["lower_exclusive"], c["upper_inclusive"]
        if (lo is None or spi > lo) and (hi is None or spi <= hi):
            return c["id"]
    return None


def _validate(record: dict, meta: dict) -> dict:
    schema = meta["features"]
    missing = [f for f in schema["names"] if f not in record]
    if missing:
        raise InputError(f"missing features: {missing}")
    if record["province_id"] not in meta["provinces"]:
        raise InputError(f"unknown province_id {record['province_id']!r}")
    row = {}
    for f in schema["names"]:
        v = record[f]
        if f == "province_id":
            row[f] = v
            continue
        if (
            isinstance(v, bool)
            or not isinstance(v, (int, float))
            or not math.isfinite(v)
        ):
            raise InputError(f"{f} must be a finite number, got {v!r}")
        row[f] = float(v)
    for key in ("forecast_month", "data_cutoff"):
        if key not in record:
            raise InputError(f"missing {key}")
    return row


def predict(
    bundle: dict, records: list[dict], issued_at: str | None = None
) -> list[dict]:
    meta, models = bundle["meta"], bundle["models"]
    rows = [_validate(r, meta) for r in records]
    X = pd.DataFrame(rows, columns=meta["features"]["names"])
    dt = models["decision_tree"].predict(X)
    knn = models["knn"].predict(X)
    labels = {c["id"]: c["label"] for c in meta["drought_classes"]}
    issued = issued_at or datetime.now(UTC).isoformat(timespec="seconds")
    out = []
    for r, d, k in zip(records, dt, knn):
        knn_cls = classify(float(k), meta["drought_classes"])
        out.append(
            {
                "province_id": r["province_id"],
                "province": meta["provinces"][r["province_id"]],
                "forecast_month": r["forecast_month"],
                "issued_at": issued,
                "data_cutoff": r["data_cutoff"],
                "decision_tree_class": int(d),
                "decision_tree_severity": labels[int(d)],
                "knn_predicted_spi3": round(float(k), 4),
                "knn_derived_class": knn_cls,
                "knn_severity": labels.get(knn_cls, "No data"),
                "models_agree": None if knn_cls is None else bool(int(d) == knn_cls),
                "decision_tree_model_version": meta["models"]["decision_tree"][
                    "version"
                ],
                "knn_model_version": meta["models"]["knn"]["version"],
                "prediction_provider": PROVIDER,
                "is_synthetic": False,
            }
        )
    return out
