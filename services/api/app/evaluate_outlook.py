"""Test the probability outlook on held-out months against the trained models and baselines.

Usage (from services/api): python -m app.evaluate_outlook [--first 2021-01 --last 2025-12]
Uses only real stored rows. Calibration data are 1981-2010, so test months never inform the fit.
Drought event = SPI-3 <= -1 in the target month.
"""

import argparse
import json
from collections import defaultdict
from datetime import date

from sqlalchemy import select

from app.core.config import Settings
from app.db.connection import build_engine
from app.db.models import ClimateRecord, EnsoRecord, Prediction, Province
from app.predictions import SklearnPredictionProvider
from app.predictions.outlook import (
    CALIBRATION_YEARS,
    fit_monthly,
    outlook,
    spi_parameters,
)
from app.predictions.records import previous_month

CLIM_RATE = 0.1587  # P(SPI-3 <= -1) under the calibration climate, by construction


def month(text: str) -> date:
    return date.fromisoformat(text + "-01")


def scores(pairs: list[tuple[float, int]], cut: float = 0.5) -> dict:
    """Brier score, skill against the climatological rate, and recall/precision at a warning cutoff."""
    n = len(pairs)
    bs = sum((p - o) ** 2 for p, o in pairs) / n
    ref = sum((CLIM_RATE - o) ** 2 for _, o in pairs) / n
    hits = sum(1 for p, o in pairs if p >= cut and o)
    events = sum(o for _, o in pairs)
    alarms = sum(1 for p, _ in pairs if p >= cut)
    return {
        "brier": round(bs, 4),
        "brier_skill_vs_climatology": round(1 - bs / ref, 3),
        "cutoff": cut,
        "drought_recall": round(hits / events, 3) if events else None,
        "drought_precision": round(hits / alarms, 3) if alarms else None,
    }


def evaluate(
    connection, settings: Settings, first: date, last: date, cut: float = 0.5
) -> dict:
    provider = SklearnPredictionProvider(settings)
    provider.bundle()
    sp = spi_parameters(provider.dir)
    clip = sp["clip"]
    rows = connection.execute(
        select(
            Province.code,
            ClimateRecord.observation_month,
            ClimateRecord.rainfall_mm,
            ClimateRecord.spi3,
        )
        .join(Province, Province.id == ClimateRecord.province_id)
        .where(ClimateRecord.is_synthetic.is_(False))
    ).all()
    rain = {(r.code, r.observation_month): float(r.rainfall_mm) for r in rows}
    spi = {(r.code, r.observation_month): r.spi3 for r in rows}
    calib = defaultdict(list)
    for (code, m), v in rain.items():
        if CALIBRATION_YEARS[0] <= m.year <= CALIBRATION_YEARS[1]:
            calib[(code, m.month)].append(v)
    fits = {k: fit_monthly(v) for k, v in calib.items()}
    oni = dict(
        connection.execute(
            select(EnsoRecord.observation_month, EnsoRecord.oni).where(
                EnsoRecord.is_synthetic.is_(False)
            )
        ).all()
    )

    def phase(target: date) -> int | None:
        # Latest ONI published by the issue date is centred two months before the target.
        v = oni.get(previous_month(previous_month(target)))
        return None if v is None else (v >= 0.5) - (v <= -0.5)

    def enso_fit(code: str, target: date):
        ph = phase(target)
        years = [
            rain[(code, date(y, target.month, 1))]
            for y in range(CALIBRATION_YEARS[0], CALIBRATION_YEARS[1] + 1)
            if phase(date(y, target.month, 1)) == ph and (code, date(y, target.month, 1)) in rain
        ]
        # Too few same-phase years: use the full climatology instead.
        return fit_monthly(years, min_years=6) if len(years) >= 6 else fits[(code, target.month)]
    stored = {
        (r.code, r.forecast_month): r
        for r in connection.execute(
            select(
                Province.code,
                Prediction.forecast_month,
                Prediction.decision_tree_class,
                Prediction.knn_derived_class,
            )
            .join(Province, Province.id == Prediction.province_id)
            .where(Prediction.provider == "sklearn")
        )
    }

    out = defaultdict(list)
    for code in sorted({c for c, _ in rain}):
        target = first
        while target <= last:
            obs, before = previous_month(target), previous_month(previous_month(target))
            keys = [(code, before), (code, obs), (code, target)]
            if all(k in rain for k in keys) and spi[(code, target)] is not None:
                event = int(spi[(code, target)] <= -1)
                o = outlook(
                    rain[keys[0]] + rain[keys[1]],
                    fits[(code, target.month)],
                    sp["parameters"][code][str(target.month)],
                    clip,
                )
                out["outlook"].append((o.drought_probability, event))
                oe = outlook(
                    rain[keys[0]] + rain[keys[1]],
                    enso_fit(code, target),
                    sp["parameters"][code][str(target.month)],
                    clip,
                )
                out["outlook_enso"].append((oe.drought_probability, event))
                out["persistence"].append((float(spi[(code, obs)] <= -1), event))
                if (p := stored.get((code, target))) is not None:
                    out["decision_tree"].append(
                        (float(p.decision_tree_class >= 1), event)
                    )
                    out["knn"].append((float(p.knn_derived_class >= 1), event))
                    out["outlook_same_rows"].append((o.drought_probability, event))
            target = date(target.year + target.month // 12, target.month % 12 + 1, 1)

    return {
        "period": [first.isoformat()[:7], last.isoformat()[:7]],
        "n": {k: len(v) for k, v in out.items()},
        "drought_events": sum(o for _, o in out["outlook"]),
        # The cutoff applies to the outlook probability; the models and persistence are 0/1 already.
        "results": {k: scores(v, cut) for k, v in out.items()},
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--first", default="2021-01")
    ap.add_argument("--last", default="2025-12")
    ap.add_argument(
        "--cutoff", type=float, default=0.5, help="warning cutoff for the probability"
    )
    args = ap.parse_args()
    settings = Settings()
    engine = build_engine(settings.database_url, settings.libpq_dir)
    if engine is None:
        ap.error("Set DATABASE_URL")
    try:
        with engine.connect() as c:
            print(
                json.dumps(
                    evaluate(
                        c, settings, month(args.first), month(args.last), args.cutoff
                    ),
                    indent=2,
                )
            )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
