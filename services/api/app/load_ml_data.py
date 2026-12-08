"""Load the reviewed ML bundle's real CHIRPS/ONI observations, register the model versions and
store out-of-sample predictions (observation months from 2020-12, i.e. forecasts from 2021-01).

Usage (from services/api):
    python -m app.load_ml_data [--keep-demo]     full load from the bundle
    python -m app.load_ml_data --update FILE     add new months from ml/src/update.py and forecast them

A full load replaces the rows this loader wrote. Without --keep-demo the synthetic demo rows are
removed so charts do not mix demo and real data; `tigaman-seed` restores them. An update only adds
months that are not stored yet.
"""

import argparse
import csv
import json
import math
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import Connection, insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from tigaman_climate import classify_spi3

from app.core.config import Settings
from app.db.connection import build_engine
from app.db.models import ClimateRecord, EnsoRecord, ModelVersion, Prediction, Province
from app.predictions import (
    H2_PROVIDER,
    SklearnPredictionProvider,
    month_plus,
    next_month,
)
from app.predictions.records import load_features, prediction_values, version_ids

# Area-weighted provincial mean of CHIRPS monthly; SPI-3 gamma, 1981-2010 calibration.
CLIMATE_SOURCE = "CHIRPS v3.0"
# Preliminary CHIRPS: fewer stations; replaced by the final value once that is published.
PRELIM_SOURCE = "CHIRPS v3.0 preliminary"
ENSO_SOURCE = "NOAA CPC ONI (ERSSTv5)"
FIRST_PREDICTION_MONTH = date(2020, 12, 1)  # earlier months were used to fit the models


def enso_phase(oni: Decimal) -> str:
    return (
        "el_nino"
        if oni >= Decimal("0.5")
        else "la_nina"
        if oni <= Decimal("-0.5")
        else "neutral"
    )


def read_climate_csv(path) -> tuple[list[dict], list[dict]]:
    """Rows of a bundle climate_with_spi3.csv or an update CSV (same column names)."""
    climate, enso = [], {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            month = date.fromisoformat(row["date"])
            rain = float(row["rainfall_mm"]) if row["rainfall_mm"] else math.nan
            if math.isnan(rain):
                continue
            spi = Decimal(f"{float(row['spi3']):.3f}") if row["spi3"] else None
            provisional = row.get("status") == "provisional"
            climate.append(
                {
                    "province_code": row["province_id"],
                    "observation_month": month,
                    "rainfall_mm": Decimal(f"{rain:.2f}"),
                    "spi3": spi,
                    # Class from the stored (rounded) SPI-3 so the database check always agrees.
                    "drought_class": classify_spi3(spi) if spi is not None else None,
                    "data_source": PRELIM_SOURCE if provisional else CLIMATE_SOURCE,
                    "is_synthetic": False,
                    # Final monthly data appears around the 20th of the following month,
                    # preliminary data on the 2nd.
                    "available_at": datetime.combine(
                        next_month(month), datetime.min.time(), UTC
                    ).replace(day=2 if provisional else 20),
                }
            )
            if row["oni"]:
                oni = Decimal(row["oni"])
                enso[month] = {
                    "observation_month": month,
                    "oni": oni,
                    "enso_phase": enso_phase(oni),
                    "data_source": ENSO_SOURCE,
                    "is_synthetic": False,
                    # Same rule as the training pipeline: first day of centre month + 2.
                    "available_at": datetime.combine(
                        month_plus(month, 2), datetime.min.time(), UTC
                    ),
                }
    return climate, list(enso.values())


def load(connection: Connection, settings: Settings, keep_demo: bool) -> dict:
    provider = SklearnPredictionProvider(settings)
    bundle = (
        provider.bundle()
    )  # raises ProviderUnavailable on a missing or altered bundle
    meta = bundle["meta"]
    climate, enso = read_climate_csv(provider.dir / "climate_with_spi3.csv")
    ids = dict(connection.execute(select(Province.code, Province.id)).all())

    pred, clim, ens = (
        Prediction.__table__,
        ClimateRecord.__table__,
        EnsoRecord.__table__,
    )
    connection.execute(
        pred.delete().where(pred.c.provider.in_(["sklearn", H2_PROVIDER]))
    )
    connection.execute(clim.delete().where(clim.c.data_source == CLIMATE_SOURCE))
    connection.execute(ens.delete().where(ens.c.data_source == ENSO_SOURCE))
    if not keep_demo:
        connection.execute(pred.delete().where(pred.c.is_synthetic))
        connection.execute(clim.delete().where(clim.c.is_synthetic))
        connection.execute(ens.delete().where(ens.c.is_synthetic))
    connection.execute(
        clim.insert(),
        [
            {
                **{k: v for k, v in r.items() if k != "province_code"},
                "province_id": ids[r["province_code"]],
            }
            for r in climate
        ],
    )
    connection.execute(ens.insert(), enso)

    models = ModelVersion.__table__
    ev = json.loads(
        (provider.dir / "model_evaluation.json").read_text(encoding="utf-8")
    )
    for key, name in (
        ("decision_tree", "decision_tree_classifier"),
        ("knn", "knn_regressor"),
    ):
        m = meta["models"][key]
        values = {
            "model_name": name,
            "algorithm": key,  # same short names as the seed; the UI groups by them
            "version": m["version"],
            "status": "active",
            "metadata_json": {
                "estimator": m["algorithm"],
                "hyperparameters": m["hyperparameters"],
                "trained_at": meta["trained_at"],
                "periods_by_target_month": meta["periods_by_target_month"],
                "test_period": ev["test_period"],
            },
        }
        connection.execute(
            pg_insert(models)
            .values(
                **{
                    ("metadata" if k == "metadata_json" else k): v
                    for k, v in values.items()
                }
            )
            .on_conflict_do_update(
                index_elements=[models.c.model_name, models.c.version],
                set_={"status": "active", "algorithm": key},
            )
        )

    # Placeholder "unavailable" rows from the seed would show as "Not trained yet".
    connection.execute(models.delete().where(models.c.status == "unavailable"))

    latest = max(r["observation_month"] for r in climate)
    return {
        "climate": len(climate),
        "enso": len(enso),
        "predictions": store_predictions(
            connection, provider, ids, FIRST_PREDICTION_MONTH, latest
        ),
        "predictions_2_months": store_h2(
            connection, settings, ids, FIRST_PREDICTION_MONTH, latest
        ),
        "latest": latest.isoformat()[:7],
    }


def store_predictions(connection, provider, ids: dict, first: date, last: date) -> int:
    """Forecasts for observation months first..last wherever all model inputs exist."""
    stored = 0
    for code, province_id in ids.items():
        provider.features = lambda c, m, pid=province_id: load_features(
            connection, pid, c, m, provider.horizon
        )
        done = set(
            connection.scalars(
                select(Prediction.forecast_month).where(
                    Prediction.province_id == province_id,
                    Prediction.provider == provider.name,
                )
            )
        )
        month = first
        while month <= last:
            if (
                month_plus(month, provider.horizon) not in done
                and provider.features(code, month) is not None
            ):
                result = provider.predict(code, month)
                connection.execute(
                    insert(Prediction).values(
                        **prediction_values(result),
                        **version_ids(connection, result),
                        province_id=province_id,
                    )
                )
                stored += 1
            month = next_month(month)
    return stored


def store_h2(connection, settings: Settings, ids: dict, first: date, last: date) -> int:
    """Two-months-ahead forecasts, when MODEL_H2_ARTIFACT_DIR is set. 2-month models are not registered
    in model_versions (the model list shows the 1-month models), so their version ids stay empty."""
    if settings.model_h2_artifact_dir is None:
        return 0
    provider = SklearnPredictionProvider(settings, horizon=2)
    provider.bundle()  # refuse an unverified bundle
    return store_predictions(connection, provider, ids, first, last)


def update(connection: Connection, settings: Settings, path) -> dict:
    """Add the months in an update CSV that are not stored yet, then forecast from them."""
    provider = SklearnPredictionProvider(settings)
    provider.bundle()  # refuse to add data the models cannot serve
    climate, enso = read_climate_csv(path)
    ids = dict(connection.execute(select(Province.code, Province.id)).all())
    clim, ens = ClimateRecord.__table__, EnsoRecord.__table__
    stored = {
        (r.province_id, r.observation_month): r.data_source
        for r in connection.execute(
            select(
                clim.c.province_id, clim.c.observation_month, clim.c.data_source
            ).where(clim.c.is_synthetic.is_(False))
        )
    }
    # Preliminary rows are replaced by any newer value (final, or a re-issued preliminary), and the
    # forecasts that used them (observation months m..m+2, forecast months m+1..m+3, or m+2..m+4 at 2 months) are regenerated.
    replace = [
        (ids[r["province_code"]], r["observation_month"])
        for r in climate
        if stored.get((ids[r["province_code"]], r["observation_month"]))
        == PRELIM_SOURCE
    ]
    pred = Prediction.__table__
    for pid, m in replace:
        connection.execute(
            clim.delete().where(
                clim.c.province_id == pid,
                clim.c.observation_month == m,
                clim.c.is_synthetic.is_(False),
            )
        )
        connection.execute(
            pred.delete().where(
                pred.c.province_id == pid,
                pred.c.provider.in_(["sklearn", H2_PROVIDER]),
                pred.c.forecast_month.in_([month_plus(m, k) for k in (1, 2, 3, 4)]),
            )
        )
    have = set(stored) - set(replace)
    new = [
        {
            **{k: v for k, v in r.items() if k != "province_code"},
            "province_id": ids[r["province_code"]],
        }
        for r in climate
        if (ids[r["province_code"]], r["observation_month"]) not in have
    ]
    have_enso = set(
        connection.scalars(
            select(ens.c.observation_month).where(ens.c.is_synthetic.is_(False))
        ).all()
    )
    new_enso = [e for e in enso if e["observation_month"] not in have_enso]
    if new:
        connection.execute(clim.insert(), new)
    if new_enso:
        connection.execute(ens.insert(), new_enso)
    months = sorted({r["observation_month"] for r in new})
    # Through the latest stored month: forecasts after a replaced month were deleted above.
    latest = max([m for _, m in stored] + months, default=None)
    added = (
        store_predictions(connection, provider, ids, months[0], latest) if months else 0
    )
    added_h2 = store_h2(connection, settings, ids, months[0], latest) if months else 0
    return {
        "climate_added": len(new),
        "provisional_replaced": len(replace),
        "enso_added": len(new_enso),
        "predictions": added,
        "predictions_2_months": added_h2,
        "months": [m.isoformat()[:7] for m in months],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--keep-demo", action="store_true", help="Keep synthetic demo rows"
    )
    parser.add_argument(
        "--update", type=Path, metavar="FILE", help="Add new months from an update CSV"
    )
    args = parser.parse_args()
    settings = Settings()
    engine = build_engine(settings.database_url, settings.libpq_dir)
    if engine is None:
        parser.error("Set DATABASE_URL")
    try:
        with engine.begin() as connection:
            if args.update:
                print(update(connection, settings, args.update))
            else:
                print(load(connection, settings, args.keep_demo))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
