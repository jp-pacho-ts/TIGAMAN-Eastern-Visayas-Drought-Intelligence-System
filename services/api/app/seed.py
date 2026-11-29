"""Load reproducible synthetic observations for the TIGAMAN demo."""

import argparse
import csv
import random
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import Connection
from tigaman_climate import classify_spi3

from app.core.config import REPO_ROOT, Settings
from app.db.connection import build_engine
from app.db.models import ClimateRecord, EnsoRecord, ModelVersion, Province
from app.predictions import MockPredictionProvider, PredictionInputs
from app.predictions.records import prediction_table, prediction_values

SEED = 20261129
SOURCE = f"TIGAMAN synthetic demo (seed {SEED})"
PROVINCES = (
    ("PH-BIL", "Biliran", 0.95),
    ("PH-EAS", "Eastern Samar", 1.20),
    ("PH-LEY", "Leyte", 0.90),
    ("PH-NSA", "Northern Samar", 1.05),
    ("PH-WSA", "Samar", 1.00),
    ("PH-SLE", "Southern Leyte", 1.10),
)
# Illustrative monthly rainfall baselines in mm, with a November–January peak.
RAINFALL_MM = (320, 235, 180, 130, 145, 185, 175, 150, 185, 250, 350, 380)
# An illustrative warm event followed by cooling. These are synthetic baselines.
ONI_BASELINE = (
    -0.6,
    -0.4,
    -0.2,
    0.0,
    0.2,
    0.5,
    0.7,
    1.0,
    1.3,
    1.6,
    1.8,
    1.9,
    1.8,
    1.5,
    1.2,
    0.8,
    0.4,
    0.2,
    0.0,
    -0.1,
    -0.3,
    -0.4,
    -0.5,
    -0.7,
    -0.8,
    -0.7,
    -0.6,
    -0.4,
    -0.2,
    0.0,
    0.1,
    0.0,
    -0.2,
    -0.3,
    -0.5,
    -0.6,
)
MISSING_SPI3 = {
    ("PH-BIL", date(2023, 2, 1)),
    ("PH-LEY", date(2024, 6, 1)),
    ("PH-SLE", date(2025, 9, 1)),
}
CSV_NAMES = ("climate.csv", "enso.csv", "predictions.csv")


def enso_phase(oni: Decimal) -> str:
    # ONI >= +0.5 is El Niño, ONI <= -0.5 is La Niña, and the rest is neutral.
    if oni >= Decimal("0.5"):
        return "el_nino"
    if oni <= Decimal("-0.5"):
        return "la_nina"
    return "neutral"


def generate_observations() -> tuple[list[dict], list[dict]]:
    rng = random.Random(SEED)
    climate = []
    enso = []
    for offset, baseline in enumerate(ONI_BASELINE):
        year, month_index = divmod(offset, 12)
        month = date(2023 + year, month_index + 1, 1)
        available_at = datetime(
            month.year + month.month // 12, month.month % 12 + 1, 10, tzinfo=UTC
        )
        observation = {
            "observation_month": month,
            "data_source": SOURCE,
            "is_synthetic": True,
            "available_at": available_at,
        }
        oni = Decimal(f"{baseline + rng.uniform(-0.08, 0.08):.2f}")
        enso.append(observation | {"oni": oni, "enso_phase": enso_phase(oni)})
        for code, _, rainfall_scale in PROVINCES:
            rainfall = RAINFALL_MM[month_index] * rainfall_scale
            rainfall *= 1 - 0.12 * float(oni) + rng.uniform(-0.23, 0.23)
            # Draw SPI-3 directly with an ONI bias. It is not calculated from rainfall.
            spi3_draw = -0.8 * float(oni) + rng.gauss(0, 0.65)
            spi3 = None
            if (code, month) not in MISSING_SPI3:
                spi3 = Decimal(f"{max(-5, min(5, spi3_draw)):.3f}")
            climate.append(
                {
                    "province_code": code,
                    **observation,
                    "rainfall_mm": Decimal(f"{rainfall:.2f}"),
                    "spi3": spi3,
                    "drought_class": classify_spi3(spi3),
                }
            )
    return climate, enso


def generate_demo_predictions(climate: list[dict], enso: list[dict]) -> list[dict]:
    oni_by_month = {row["observation_month"]: row["oni"] for row in enso}
    inputs = {
        (row["province_code"], row["observation_month"]): PredictionInputs(
            row["spi3"], oni_by_month.get(row["observation_month"]), row["available_at"]
        )
        for row in climate
        if row["spi3"] is not None
    }
    provider = MockPredictionProvider(lambda province, month: inputs[province, month])
    return [
        {"province_code": province, "observation_month": month}
        | prediction_values(provider.predict(province, month))
        for province, month in inputs
    ]


def write_csvs(output_dir: Path, climate: list[dict], enso: list[dict]) -> None:
    predictions = [
        row | {"models_agree": str(row["models_agree"]).lower()}
        for row in generate_demo_predictions(climate, enso)
    ]
    for filename, rows in zip(CSV_NAMES, (climate, enso, predictions), strict=True):
        with (output_dir / filename).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=list(rows[0]), lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(row | {"is_synthetic": "true"} for row in rows)


def seed_database(
    connection: Connection, climate: list[dict], enso: list[dict]
) -> None:
    """Replace demo observations and predictions inside the caller's transaction."""
    # Serialize seed runs so a concurrent replacement sees the preceding commit.
    connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": SEED})

    provinces = Province.__table__
    connection.execute(
        insert(provinces).on_conflict_do_nothing(index_elements=[provinces.c.code]),
        [{"code": code, "name": name} for code, name, _ in PROVINCES],
    )
    province_ids = {
        code: province_id
        for code, province_id in connection.execute(
            select(provinces.c.code, provinces.c.id)
        )
    }

    climate_table = ClimateRecord.__table__
    enso_table = EnsoRecord.__table__
    connection.execute(climate_table.delete().where(climate_table.c.is_synthetic))
    connection.execute(enso_table.delete().where(enso_table.c.is_synthetic))
    climate_values = []
    for record in climate:
        values = dict(record)
        values["province_id"] = province_ids[values.pop("province_code")]
        climate_values.append(values)
    connection.execute(climate_table.insert(), climate_values)
    connection.execute(enso_table.insert(), enso)

    connection.execute(prediction_table.delete().where(prediction_table.c.is_synthetic))
    predictions = generate_demo_predictions(climate, enso)
    for row in predictions:
        row["province_id"] = province_ids[row.pop("province_code")]
        del row["observation_month"]
    if predictions:
        connection.execute(prediction_table.insert(), predictions)

    models = ModelVersion.__table__
    connection.execute(
        insert(models).on_conflict_do_nothing(
            index_elements=[models.c.model_name, models.c.version]
        ),
        [
            {
                "model_name": name,
                "algorithm": algorithm,
                "version": "unavailable",
                "status": "unavailable",
            }
            for name, algorithm in (
                ("decision_tree_classifier", "decision_tree"),
                ("knn_regressor", "knn"),
            )
        ],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database-url", help="Override DATABASE_URL from the environment or .env"
    )
    args = parser.parse_args()
    settings = Settings()
    engine = build_engine(
        args.database_url or settings.database_url, settings.libpq_dir
    )
    if engine is None:
        parser.error("Set DATABASE_URL or provide --database-url")

    try:
        output_dir = REPO_ROOT / "data" / "demo"
        output_dir.mkdir(parents=True, exist_ok=True)
        climate, enso = generate_observations()
        with TemporaryDirectory(dir=output_dir) as temporary:
            staging_dir = Path(temporary)
            write_csvs(staging_dir, climate, enso)
            with engine.begin() as connection:
                seed_database(connection, climate, enso)
            for filename in CSV_NAMES:
                (staging_dir / filename).replace(output_dir / filename)
    finally:
        engine.dispose()
    print(
        f"Seeded {len(climate)} synthetic climate rows and {len(enso)} synthetic ENSO rows."
    )


if __name__ == "__main__":
    main()
