"""SPI-3 (McKee et al. 1993; Guttman 1999): gamma fit per province and calendar month on a fixed
calibration period, zero-rain mixture, transformed to the standard normal. Parameters are frozen after fitting."""

import numpy as np
import pandas as pd
from scipy import stats

MIN_SAMPLES = 25


def accumulate(df: pd.DataFrame, scale: int) -> pd.Series:
    """Rolling scale-month total per province. Needs a complete monthly calendar; any missing month gives NaN."""
    df = df.sort_values(["province_id", "date"])
    gaps = df.groupby("province_id")["date"].diff().dropna().dt.days
    if (gaps > 31).any():
        raise ValueError("calendar has gaps; build the full calendar first")
    return df.groupby("province_id")["rainfall_mm"].transform(lambda s: s.rolling(scale, min_periods=scale).sum())


def fit(df: pd.DataFrame, acc_col: str, start_year: int, end_year: int) -> dict:
    """Gamma MLE (loc=0) on positive totals plus zero probability, per (province_id, month)."""
    cal = df[(df.date.dt.year >= start_year) & (df.date.dt.year <= end_year)]
    params = {}
    for (pid, month), g in cal.groupby(["province_id", cal.date.dt.month]):
        x = g[acc_col].dropna().to_numpy()
        if len(x) < MIN_SAMPLES:
            raise ValueError(f"{pid} month {month}: only {len(x)} calibration values (need {MIN_SAMPLES})")
        pos = x[x > 0]
        alpha, _, beta = stats.gamma.fit(pos, floc=0)
        ks = stats.kstest(pos, "gamma", args=(alpha, 0, beta))
        params.setdefault(pid, {})[str(int(month))] = {
            "alpha": float(alpha), "beta": float(beta),
            "n": int(len(x)), "n_zero": int((x == 0).sum()),
            "ks_statistic": float(ks.statistic), "ks_pvalue": float(ks.pvalue),
        }
    return params


def transform(values, months, provinces, params: dict, clip: float = 3.09) -> np.ndarray:
    """SPI for each value. Zeros use the centre-of-mass probability of Stagge et al. (2015)."""
    out = np.full(len(values), np.nan)
    for i, (x, m, pid) in enumerate(zip(values, months, provinces)):
        if not np.isfinite(x):
            continue
        p = params[pid][str(int(m))]
        n, n0 = p["n"], p["n_zero"]
        q0 = n0 / n
        if x <= 0:
            h = (n0 + 1) / (2 * (n + 1))
        else:
            h = q0 + (1 - q0) * stats.gamma.cdf(x, p["alpha"], scale=p["beta"])
        out[i] = np.clip(stats.norm.ppf(np.clip(h, 1e-12, 1 - 1e-12)), -clip, clip)
    return out
