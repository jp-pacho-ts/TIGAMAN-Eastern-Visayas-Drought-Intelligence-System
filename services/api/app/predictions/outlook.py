"""Drought probability for next month from rainfall already observed.

SPI-3 for target month m+1 uses the rainfall of m-1, m and m+1. The first two are known when the
outlook is issued, so only next month's rainfall R is uncertain:

    SPI-3 = Phi^-1( H(K + R) ),  K = rain(m-1) + rain(m),  H = the frozen SPI-3 gamma CDF of month m+1

R follows the 1981-2010 climatology of that province and calendar month (gamma fit, the same
calibration period as SPI-3). Each class boundary on SPI-3 maps to a rainfall threshold, so the
class probabilities are exact under that climatology. No rainfall forecast is used: the outlook
says how likely drought is given the rain so far, if next month brings typical rain.
"""

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from functools import cache
from pathlib import Path

from scipy import stats

CALIBRATION_YEARS = (1981, 2010)
# Upper SPI-3 boundaries of classes 3, 2, 1 (drought-classes.json); class 0 is everything above -1.
BOUNDARIES = (-2.0, -1.5, -1.0)
QUANTILES = (0.1, 0.5, 0.9)
MIN_YEARS = 25  # same minimum as the SPI-3 fit


@dataclass(frozen=True)
class Outlook:
    class_probabilities: tuple[float, float, float, float]  # classes 0..3
    spi3_quantiles: tuple[float, float, float]  # 10th, 50th, 90th percentile

    @property
    def drought_probability(self) -> float:
        return 1 - self.class_probabilities[0]


def h(total: float, p: dict) -> float:
    """SPI-3 cumulative probability with the zero-rain mixture, as ml/src/drought/spi.py."""
    q0 = p["n_zero"] / p["n"]
    if total <= 0:
        return (p["n_zero"] + 1) / (2 * (p["n"] + 1))
    return q0 + (1 - q0) * stats.gamma.cdf(total, p["alpha"], scale=p["beta"])


def spi3(total: float, p: dict, clip: float) -> float:
    q = min(max(h(total, p), 1e-12), 1 - 1e-12)
    return float(min(max(stats.norm.ppf(q), -clip), clip))


def total_at(spi: float, p: dict) -> float:
    """3-month total whose SPI-3 equals spi (0 if the boundary falls in the zero-rain mass)."""
    q0 = p["n_zero"] / p["n"]
    target = stats.norm.cdf(spi)
    if target <= q0:
        return 0.0
    return float(stats.gamma.ppf((target - q0) / (1 - q0), p["alpha"], scale=p["beta"]))


Monthly = tuple[
    float, float, float
]  # (zero-rain probability, gamma shape, gamma scale)


def rain_cdf(x: float, m: Monthly) -> float:
    q0, a, scale = m
    return 0.0 if x < 0 else q0 + (1 - q0) * float(stats.gamma.cdf(x, a, scale=scale))


def rain_quantile(q: float, m: Monthly) -> float:
    q0, a, scale = m
    return (
        0.0 if q <= q0 else float(stats.gamma.ppf((q - q0) / (1 - q0), a, scale=scale))
    )


def outlook(known: float, monthly: Monthly, p: dict, clip: float) -> Outlook:
    """known = rain of the two observed months; monthly = next month's rain climatology."""

    def p_below(spi: float) -> float:
        # SPI-3 <= spi exactly when next month's rain <= the threshold total minus the known rain.
        return rain_cdf(total_at(spi, p) - known, monthly)

    extreme, severe_or_worse, drought = (p_below(b) for b in BOUNDARIES)
    probs = (1 - drought, drought - severe_or_worse, severe_or_worse - extreme, extreme)
    quantiles = tuple(
        spi3(known + rain_quantile(q, monthly), p, clip) for q in QUANTILES
    )
    return Outlook(class_probabilities=probs, spi3_quantiles=quantiles)


def fit_monthly(values: list[float], min_years: int = MIN_YEARS) -> Monthly:
    """Zero-rain share plus a gamma (loc=0) fit to one calendar month's positive rainfall."""
    positive = [v for v in values if v > 0]
    if len(values) < min_years or len(positive) < 2:
        raise ValueError(f"need {min_years} calibration values, got {len(values)}")
    a, _, scale = stats.gamma.fit(positive, floc=0)
    return 1 - len(positive) / len(values), float(a), float(scale)


@cache
def spi_parameters(bundle_dir: Path) -> dict:
    """The bundle's frozen SPI-3 parameters, after checking them against its checksum file."""
    raw = (bundle_dir / "spi3_parameters.json").read_bytes()
    sums = json.loads(
        (bundle_dir / "artifact_checksums.json").read_text(encoding="utf-8")
    )
    if hashlib.sha256(raw).hexdigest() != sums["files"].get("spi3_parameters.json"):
        raise ValueError("spi3_parameters.json does not match artifact_checksums.json")
    return json.loads(raw)


def target_of(month: date) -> date:
    return date(month.year + month.month // 12, month.month % 12 + 1, 1)


WARNING_CUTOFF = (
    0.3  # chosen on 2011-2020 (best F1), then tested on 2021-2025; see evaluate_outlook
)


def province_outlooks(connection, bundle_dir: Path, month: date | None) -> list[dict]:
    """Outlook per province for observation month `month` (default: latest real month)."""
    from sqlalchemy import select

    from app.db.models import ClimateRecord, Province
    from app.predictions.records import previous_month

    sp = spi_parameters(bundle_dir)
    rows = connection.execute(
        select(
            Province.code, ClimateRecord.observation_month, ClimateRecord.rainfall_mm
        )
        .join(Province, Province.id == ClimateRecord.province_id)
        .where(ClimateRecord.is_synthetic.is_(False))
    ).all()
    rain = {(r.code, r.observation_month): float(r.rainfall_mm) for r in rows}
    if not rain:
        return []
    month = month or max(m for _, m in rain)
    target, before = target_of(month), previous_month(month)
    out = []
    for code in sorted({c for c, _ in rain}):
        if (code, month) not in rain or (code, before) not in rain:
            continue
        calib = [
            v
            for (c, m), v in rain.items()
            if c == code
            and m.month == target.month
            and CALIBRATION_YEARS[0] <= m.year <= CALIBRATION_YEARS[1]
        ]
        o = outlook(
            rain[(code, before)] + rain[(code, month)],
            fit_monthly(calib),
            sp["parameters"][code][str(target.month)],
            sp["clip"],
        )
        out.append(
            {
                "province": code,
                "observation_month": month,
                "forecast_month": target,
                "outlook": o,
            }
        )
    return out
