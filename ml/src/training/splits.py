"""Chronological partitions by target month. All provinces of one target month share a partition."""

import numpy as np
import pandas as pd


def assign(target_date: pd.Series, periods: dict) -> pd.Series:
    out = pd.Series(pd.NA, index=target_date.index, dtype="object")
    for name, (start, end) in periods.items():
        lo, hi = pd.Timestamp(start), pd.Timestamp(end) + pd.offsets.MonthEnd(0)
        out[(target_date >= lo) & (target_date <= hi)] = name
    return out


def check(df: pd.DataFrame, split_col: str = "split") -> dict:
    """No target month in two partitions, partitions in time order, no duplicate rows."""
    per_month = df.dropna(subset=[split_col]).groupby("target_date")[split_col].nunique()
    if (per_month > 1).any():
        raise ValueError("a target month falls in more than one partition")
    if df.duplicated(["province_id", "target_date"]).any():
        raise ValueError("duplicate province-month rows")
    spans = df.dropna(subset=[split_col]).groupby(split_col)["target_date"].agg(["min", "max", "count"])
    order = spans.sort_values("min")
    if not (order["max"].shift(1).dropna().to_numpy() < order["min"].iloc[1:].to_numpy()).all():
        raise ValueError("partitions overlap in time")
    return {k: {"first": v["min"].strftime("%Y-%m"), "last": v["max"].strftime("%Y-%m"), "rows": int(v["count"])}
            for k, v in spans.iterrows()}


def expanding_folds(target_date: pd.Series, val_years: list[int]) -> list[tuple[np.ndarray, np.ndarray]]:
    """Fold k trains on all target months before year y_k and validates on year y_k (positional indices)."""
    years = target_date.dt.year.to_numpy()
    folds = []
    for y in val_years:
        tr, va = np.flatnonzero(years < y), np.flatnonzero(years == y)
        if len(tr) == 0 or len(va) == 0:
            raise ValueError(f"empty fold for {y}")
        folds.append((tr, va))
    return folds
