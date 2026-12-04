"""Load the reviewed ML bundle's real CHIRPS/ONI observations, register the model versions and
store out-of-sample predictions (observation months from 2020-12, i.e. forecasts from 2021-01).

Usage (from services/api): python -m app.load_ml_data [--keep-demo]
Re-running replaces the rows this loader wrote. Without --keep-demo the synthetic demo rows are
removed so charts do not mix demo and real data; `tigaman-seed` restores them.
"""

import argparse
import csv
import json
import math
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import Connection, insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from tigaman_climate import classify_spi3

from app.core.config import Settings
from app.db.connection import build_engine
from app.db.models import ClimateRecord, EnsoRecord, ModelVersion, Prediction, Province
from app.predictions import SklearnPredictionProvider, next_month
from app.predictions.records import load_features, prediction_values, version_ids

# Area-weighted provincial mean of CHIRPS monthly; SPI-3 gamma, 1981-2010 calibration.
CLIMATE_SOURCE = "CHIRPS v3.0"
ENSO_SOURCE = "NOAA CPC ONI (ERSSTv5)"
FIRST_PREDICTION_MONTH = date(2020, 12, 1)  # earlier months were used to fit the models


def month_plus(month: date, n: int) -> date:
    for _ in range(n):
        month = next_month(month)
    return month


def enso_phase(oni: Decimal) -> str:
    return (
        "el_nino"
        if oni >= Decimal("0.5")
        else "la_nina"
        if oni <= Decimal("-0.5")
        else "neutral"
    )


def read_bundle(bundle_dir) -> tuple[list[dict], list[dict]]:
    climate, enso = [], {}
    with open(bundle_dir / "climate_with_spi3.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            month = date.fromisoformat(row["date"])
            rain = float(row["rainfall_mm"]) if row["rainfall_mm"] else math.nan
            if math.isnan(rain):
                continue
            spi = Decimal(f"{float(row['spi3']):.3f}") if row["spi3"] else None
            climate.append(
                {
                    "province_code": row["province_id"],
                    "observation_month": month,
                    "rainfall_mm": Decimal(f"{rain:.2f}"),
                    "spi3": spi,
                    # Class from the stored (rounded) SPI-3 so the database check always agrees.
                    "drought_class": classify_spi3(spi) if spi is not None else None,
                    "data_source": CLIMATE_SOURCE,
                    "is_synthetic": False,
                    # CHIRPS final monthly data appears around the 20th of the following month.
                    "available_at": datetime.combine(
                        next_month(month), datetime.min.time(), UTC
                    ).replace(day=20),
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
    climate, enso = read_bundle(provider.dir)
    ids = dict(connection.execute(select(Province.code, Province.id)).all())

    pred, clim, ens = (
        Prediction.__table__,
        ClimateRecord.__table__,
        EnsoRecord.__table__,
    )
    connection.execute(pred.delete().where(pred.c.provider == "sklearn"))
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
    stored = 0
    for code, province_id in ids.items():
        provider.features = lambda c, m, pid=province_id: load_features(
            connection, pid, c, m
        )
        month = FIRST_PREDICTION_MONTH
        while month <= latest:
            if provider.features(code, month) is not None:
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
    return {
        "climate": len(climate),
        "enso": len(enso),
        "predictions": stored,
        "latest": latest.isoformat()[:7],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--keep-demo", action="store_true", help="Keep synthetic demo rows"
    )
    args = parser.parse_args()
    settings = Settings()
    engine = build_engine(settings.database_url, settings.libpq_dir)
    if engine is None:
        parser.error("Set DATABASE_URL")
    try:
        with engine.begin() as connection:
            print(load(connection, settings, args.keep_demo))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
