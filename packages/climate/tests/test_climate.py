import json
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest

from tigaman_climate import (
    class_label,
    classify_spi3,
    knn_derived_class,
    models_agree,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (-0.999, 0),
        (-1.0, 1),
        (-1.4999, 1),
        (-1.5, 2),
        (-2.0, 3),
        (-2.0001, 3),
        (5, 0),
        (None, None),
        (float("nan"), None),
        (float("inf"), None),
        (-float("inf"), None),
        ("x", None),
        ("-1.5", None),
        (True, None),
        (1j, None),
        (Decimal("-1.49999999999999999999"), 1),
        (Decimal("sNaN"), None),
        (Fraction(-7, 4), 2),
        (10**400, 0),
    ],
)
def test_classify_spi3(value, expected):
    assert classify_spi3(value) == expected


@pytest.mark.parametrize(
    ("cls", "expected"),
    [
        (0, "No drought"),
        (1, "Moderate drought"),
        (2, "Severe drought"),
        (3, "Extreme drought"),
        (None, "No data"),
    ],
)
def test_class_label(cls, expected):
    assert class_label(cls) == expected


@pytest.mark.parametrize(
    ("dt_class", "knn_class", "expected"),
    [(0, 0, True), (3, 0, False), (None, 2, None), (2, None, None), (None, None, None)],
)
def test_models_agree(dt_class, knn_class, expected):
    assert models_agree(dt_class, knn_class) is expected


def test_knn_regression_uses_the_same_classifier():
    assert knn_derived_class is classify_spi3


def test_contract_thresholds_match_documented_classes():
    contract_path = (
        Path(__file__).resolve().parents[2] / "contracts" / "drought-classes.json"
    )
    classes = json.loads(contract_path.read_text(encoding="utf-8"))["classes"]

    assert {
        entry["id"]: (entry["lower_exclusive"], entry["upper_inclusive"])
        for entry in classes
    } == {
        0: (-1.0, None),
        1: (-1.5, -1.0),
        2: (-2.0, -1.5),
        3: (None, -2.0),
    }
    assert len(classes) == 4
