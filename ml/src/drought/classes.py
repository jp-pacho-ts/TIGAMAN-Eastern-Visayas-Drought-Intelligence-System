"""SPI-3 drought classes read from packages/contracts/drought-classes.json (the app uses the same file)."""

import json

import numpy as np
import pandas as pd

from src.config import CONTRACT_PATH

CONTRACT = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
LABELS = {c["id"]: c["label"] for c in CONTRACT["classes"]}
MISSING_LABEL = CONTRACT["missing"]["label"]
CLASS_IDS = sorted(LABELS)


def classify(spi) -> pd.Series:
    """Class per value: lower_exclusive < spi <= upper_inclusive. Missing/NaN/inf stay <NA>, never 0."""
    s = pd.Series(spi, dtype="float64")
    out = pd.Series(pd.NA, index=s.index, dtype="Int64")
    finite = np.isfinite(s)
    for c in CONTRACT["classes"]:
        lo, hi = c["lower_exclusive"], c["upper_inclusive"]
        cond = finite & ((s > lo) if lo is not None else True) & ((s <= hi) if hi is not None else True)
        out[cond] = c["id"]
    return out


def label(cls) -> pd.Series:
    return pd.Series(cls, dtype="Int64").map(lambda c: MISSING_LABEL if pd.isna(c) else LABELS[int(c)])
