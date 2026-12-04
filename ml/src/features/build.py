"""Predictors at data month t, targets at t+1. Lags are per province on a complete calendar."""

import numpy as np
import pandas as pd

ENSO_FEATURES = ["oni", "oni_lag1"]
NUMERIC_FEATURES = [
    "rainfall", "rainfall_lag1", "rainfall_lag2", "rainfall_3month",
    "oni", "oni_lag1", "spi3", "spi3_lag1", "month_sin", "month_cos",
]
CATEGORICAL_FEATURES = ["province_id"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def build(climate: pd.DataFrame, enso: pd.DataFrame) -> pd.DataFrame:
    """climate: province_id, province, date, rainfall_mm, rainfall_3month, spi3, drought_class.
    enso: date (ONI centre month), oni, available_at.

    Issue date = first day of the target month. ONI is the latest value with available_at <= issue date,
    so a value CPC had not yet published is never used.
    """
    # Same-month ONI from the merged table is dropped: it was not published yet at the issue date.
    df = climate.drop(columns=["oni", "oni_lag1"], errors="ignore").sort_values(["province_id", "date"]).reset_index(drop=True)
    if (df.groupby("province_id")["date"].diff().dropna().dt.days > 31).any():
        raise ValueError("calendar has gaps")
    g = df.groupby("province_id")
    df["rainfall"] = df["rainfall_mm"]
    df["rainfall_lag1"] = g["rainfall_mm"].shift(1)
    df["rainfall_lag2"] = g["rainfall_mm"].shift(2)
    df["spi3_lag1"] = g["spi3"].shift(1)
    df["target_date"] = df["date"] + pd.DateOffset(months=1)
    df["target_spi3"] = g["spi3"].shift(-1)
    df["target_class"] = g["drought_class"].shift(-1).astype("Int64")
    df["issue_date"] = df["target_date"]
    df["data_cutoff"] = df["target_date"] - pd.Timedelta(days=1)

    e = enso.sort_values("date")[["date", "oni", "available_at"]].reset_index(drop=True)
    e["oni_lag1"] = e["oni"].shift(1).where(e["date"].diff().dt.days.between(28, 31))
    e = e.rename(columns={"date": "oni_month"}).sort_values("available_at")
    df = pd.merge_asof(
        df.sort_values("issue_date"), e, left_on="issue_date", right_on="available_at", direction="backward"
    ).sort_values(["province_id", "date"]).reset_index(drop=True)

    month = df["target_date"].dt.month
    df["month_sin"] = np.sin(2 * np.pi * month / 12)
    df["month_cos"] = np.cos(2 * np.pi * month / 12)
    df["features_complete"] = df[NUMERIC_FEATURES].notna().all(axis=1)
    df["has_target"] = df["target_spi3"].notna() & df["target_class"].notna()
    return df
