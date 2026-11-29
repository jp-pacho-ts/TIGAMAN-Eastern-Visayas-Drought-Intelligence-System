"""Drought classification and model agreement for TIGAMAN."""

import json
from decimal import Decimal
from math import inf
from numbers import Real
from pathlib import Path

__all__ = ["class_label", "classify_spi3", "knn_derived_class", "models_agree"]

_CONTRACT_PATH = (
    Path(__file__).resolve().parents[3] / "contracts" / "drought-classes.json"
)
_CONTRACT = json.loads(_CONTRACT_PATH.read_text(encoding="utf-8"))
_CLASSES = _CONTRACT["classes"]
_LABELS = {entry["id"]: entry["label"] for entry in _CLASSES}
_LABELS[None] = _CONTRACT["missing"]["label"]


def classify_spi3(value: object) -> int | None:
    """Return the contract class for a finite real SPI-3 value."""
    if isinstance(value, bool) or not isinstance(value, (Real, Decimal)):
        return None
    if isinstance(value, Decimal):
        if not value.is_finite():
            return None
    elif not -inf < value < inf:
        return None

    for entry in _CLASSES:
        lower = entry["lower_exclusive"]
        upper = entry["upper_inclusive"]
        if (lower is None or lower < value) and (upper is None or value <= upper):
            return entry["id"]
    return None


def class_label(cls: int | None) -> str:
    """Return the contract label for a drought class or a missing reading."""
    return _LABELS[cls]


def models_agree(dt_class: int | None, knn_class: int | None) -> bool | None:
    """Compare model classes when both are available."""
    if dt_class is None or knn_class is None:
        return None
    return bool(dt_class == knn_class)


# Classify KNN regression output with the shared SPI-3 thresholds.
knn_derived_class = classify_spi3
