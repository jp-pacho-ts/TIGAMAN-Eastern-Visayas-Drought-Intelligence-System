"""Complete province-by-month calendar, validation and the rainfall + ONI merge."""

import pandas as pd

# Physical sanity bound for a provincial monthly mean. Above this a value is treated as a data error,
# not an extreme event. Typhoon months in Eastern Visayas reach ~1,500–2,000 mm; 5,000 mm leaves wide headroom.
MAX_PLAUSIBLE_MONTHLY_MM = 5000.0


def calendar(provinces: list[dict], start: str, end: str) -> pd.DataFrame:
    months = pd.date_range(start, end, freq="MS")
    return pd.DataFrame(
        [{"province_id": p["province_id"], "province": p["province"], "date": d} for p in provinces for d in months]
    )


def merge(rain: pd.DataFrame, enso: pd.DataFrame, provinces: list[dict], start: str, end: str) -> tuple[pd.DataFrame, dict]:
    """Left-join rainfall and same-month ONI onto the full calendar. Nothing is interpolated."""
    for name, df, key in (("rainfall", rain, ["province_id", "date"]), ("enso", enso, ["date"])):
        dup = int(df.duplicated(key).sum())
        if dup:
            raise ValueError(f"{dup} duplicate {name} rows")
    unknown = set(rain.province_id) - {p["province_id"] for p in provinces}
    if unknown:
        raise ValueError(f"unknown province ids: {sorted(unknown)}")
    cal = calendar(provinces, start, end)
    df = cal.merge(rain.drop(columns=["province"], errors="ignore"), on=["province_id", "date"], how="left")
    df = df.merge(enso[["date", "oni"]], on="date", how="left")
    df["rainfall_mm"] = df["rainfall_mm"].astype(float)
    implausible = df["rainfall_mm"] > MAX_PLAUSIBLE_MONTHLY_MM
    negative = df["rainfall_mm"] < 0
    df["rainfall_flag"] = "ok"
    df.loc[df["rainfall_mm"].isna(), "rainfall_flag"] = "missing"
    df.loc[implausible | negative, "rainfall_flag"] = "invalid"
    df.loc[implausible | negative, "rainfall_mm"] = float("nan")
    df["year"], df["month"] = df.date.dt.year, df.date.dt.month
    df = df.sort_values(["province_id", "date"]).reset_index(drop=True)
    report = {
        "rows": len(df),
        "expected_rows": len(cal),
        "provinces": df.province_id.nunique(),
        "first_month": df.date.min().strftime("%Y-%m"),
        "last_month": df.date.max().strftime("%Y-%m"),
        "rainfall_missing": int((df.rainfall_flag == "missing").sum()),
        "rainfall_invalid": int((df.rainfall_flag == "invalid").sum()),
        "oni_missing": int(df.oni.isna().sum()),
        "missing_by_province": df[df.rainfall_flag != "ok"].groupby("province_id").size().to_dict(),
    }
    return df, report
