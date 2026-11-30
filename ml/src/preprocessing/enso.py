"""NOAA CPC Oceanic Niño Index (ONI): parse, map seasons to months, set availability."""

import pandas as pd

SEASONS = ["DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ"]
# Each three-month season is assigned to its centre month (DJF -> Jan, ..., NDJ -> Dec) in the year CPC lists.
CENTER_MONTH = {s: i + 1 for i, s in enumerate(SEASONS)}
# A season can only be computed after its last month ends; CPC publishes early in the following month.
# available_at = first day of (centre month + 2). Approximation of the publication date; see docs/LIMITATIONS.md.
PUBLICATION_LAG_MONTHS = 2


def parse_oni(text: str, source: str) -> pd.DataFrame:
    rows = []
    for line in text.strip().splitlines():
        parts = line.split()
        if len(parts) != 4 or parts[0] == "SEAS":
            continue
        season, year, total, anom = parts
        if season not in CENTER_MONTH:
            raise ValueError(f"unknown season {season!r}")
        rows.append({"season": season, "year": int(year), "month": CENTER_MONTH[season],
                     "sst_total": float(total), "oni": float(anom)})
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(dict(year=df.year, month=df.month, day=1))
    df["available_at"] = df["date"] + pd.DateOffset(months=PUBLICATION_LAG_MONTHS)
    df["data_source"] = source
    return df.sort_values("date").reset_index(drop=True)


def validate_oni(df: pd.DataFrame) -> dict:
    """Checks: duplicates, gaps, value range. Returns a report; raises on duplicates or impossible values."""
    dup = int(df.duplicated("date").sum())
    if dup:
        raise ValueError(f"{dup} duplicate ONI months")
    bad = df[(df.oni.abs() > 5) | df.oni.isna()]
    if len(bad):
        raise ValueError(f"ONI values outside ±5 °C or missing: {bad.date.dt.strftime('%Y-%m').tolist()}")
    full = pd.date_range(df.date.min(), df.date.max(), freq="MS")
    missing = sorted(set(full) - set(df.date))
    return {
        "first_month": df.date.min().strftime("%Y-%m"),
        "last_month": df.date.max().strftime("%Y-%m"),
        "n_months": len(df),
        "missing_months": [d.strftime("%Y-%m") for d in missing],
        "oni_min": float(df.oni.min()),
        "oni_max": float(df.oni.max()),
    }


def anomaly_state(oni: pd.Series) -> pd.Series:
    """Per-month threshold state (>= +0.5 warm, <= -0.5 cool). NOT an official El Niño/La Niña episode,
    which CPC declares only after five consecutive overlapping seasons past the threshold."""
    return pd.Series(pd.cut(oni, [-99, -0.5 - 1e-9, 0.5 - 1e-9, 99], labels=["cool", "neutral", "warm"]), index=oni.index)
