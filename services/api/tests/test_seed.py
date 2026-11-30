import csv
from contextlib import contextmanager
from datetime import UTC, date, datetime
from decimal import Decimal
from hashlib import sha256
from unittest.mock import MagicMock

import pytest
from sqlalchemy import select
from tigaman_climate import classify_spi3

from app import seed
from app.db.models import ClimateRecord, EnsoRecord, ModelVersion, Prediction, Province
from app.seed import generate_observations, write_csvs

CODES = {"PH-BIL", "PH-EAS", "PH-LEY", "PH-NSA", "PH-WSA", "PH-SLE"}
MONTHS = {date(year, month, 1) for year in range(2023, 2026) for month in range(1, 13)}
SOURCE = "TIGAMAN synthetic demo (seed 20261129)"


def test_demo_csvs_are_deterministic_and_complete(tmp_path):
    write_csvs(tmp_path, *generate_observations())
    files = [tmp_path / name for name in ("climate.csv", "enso.csv")]
    hashes = [sha256(path.read_bytes()).digest() for path in files]
    write_csvs(tmp_path, *generate_observations())
    assert hashes == [sha256(path.read_bytes()).digest() for path in files]

    with files[0].open(newline="", encoding="utf-8") as stream:
        climate = list(csv.DictReader(stream))
    with files[1].open(newline="", encoding="utf-8") as stream:
        enso = list(csv.DictReader(stream))
    assert len(climate) == 216
    assert len(enso) == 36
    assert {
        (row["province_code"], date.fromisoformat(row["observation_month"]))
        for row in climate
    } == {(code, month) for code in CODES for month in MONTHS}
    assert {date.fromisoformat(row["observation_month"]) for row in enso} == MONTHS
    assert 0 < sum(not row["spi3"] for row in climate) < len(climate)
    for row in climate:
        spi3 = Decimal(row["spi3"]) if row["spi3"] else None
        drought_class = int(row["drought_class"]) if row["drought_class"] else None
        assert drought_class == classify_spi3(spi3)
        assert (drought_class is None) == (spi3 is None)
    for row in enso:
        oni = Decimal(row["oni"])
        phase = (
            "el_nino"
            if oni >= Decimal("0.5")
            else ("la_nina" if oni <= Decimal("-0.5") else "neutral")
        )
        assert row["enso_phase"] == phase
    assert {row["enso_phase"] for row in enso} == {"el_nino", "la_nina", "neutral"}
    for row in climate + enso:
        month = date.fromisoformat(row["observation_month"])
        next_month = month.replace(
            year=month.year + month.month // 12, month=month.month % 12 + 1, day=10
        )
        assert datetime.fromisoformat(row["available_at"]) == datetime(
            next_month.year, next_month.month, 10, tzinfo=UTC
        )
        assert row["is_synthetic"] == "true"
        assert row["data_source"] == SOURCE


@pytest.mark.db
def test_reseed_replaces_demo_and_preserves_real_rows(
    migration_db, monkeypatch, tmp_path
):
    from alembic import command

    config, connection = migration_db
    command.upgrade(config, "head")

    @contextmanager
    def begin_seed_transaction():
        # The CLI commits its savepoint. The outer test transaction still rolls back.
        with connection.begin_nested():
            yield connection

    engine = MagicMock()
    engine.begin.side_effect = begin_seed_transaction
    build_engine = MagicMock(return_value=engine)
    monkeypatch.setattr(seed, "build_engine", build_engine)
    monkeypatch.setattr(seed, "REPO_ROOT", tmp_path)
    url = "postgresql+psycopg://localhost/tigaman_test"
    monkeypatch.setattr("sys.argv", ["tigaman-seed", "--database-url", url])

    climate, enso = generate_observations()
    seed.main()
    output_dir = tmp_path / "data" / "demo"
    first_csvs = {path.name: path.read_bytes() for path in output_dir.glob("*.csv")}
    provinces = Province.__table__
    climate_table = ClimateRecord.__table__
    enso_table = EnsoRecord.__table__
    non_demo = {"is_synthetic": False, "data_source": "preserve me"}
    province_id = connection.scalar(
        select(provinces.c.id).where(provinces.c.code == "PH-BIL")
    )
    climate_values = dict(climate[0])
    del climate_values["province_code"]
    connection.execute(
        climate_table.insert().values(
            climate_values | non_demo | {"province_id": province_id}
        )
    )
    connection.execute(enso_table.insert().values(enso[0] | non_demo))
    connection.execute(
        climate_table.update().where(climate_table.c.is_synthetic).values(rainfall_mm=0)
    )
    connection.execute(
        enso_table.update().where(enso_table.c.is_synthetic).values(oni=0, enso_phase="neutral")
    )
    predictions = Prediction.__table__
    first_prediction = connection.execute(select(predictions)).mappings().first()
    real_prediction = dict(first_prediction) | {
        "is_synthetic": False,
        "provider": "sklearn",
    }
    for key in ("id", "created_at"):
        del real_prediction[key]
    real_id = connection.scalar(
        predictions.insert().values(real_prediction).returning(predictions.c.id)
    )
    connection.execute(
        predictions.delete().where(predictions.c.id == first_prediction["id"])
    )
    seed.main()
    assert [call.args[0] for call in build_engine.call_args_list] == [url, url]
    assert set(first_csvs) == {"climate.csv", "enso.csv", "predictions.csv"}
    assert first_csvs == {
        path.name: path.read_bytes() for path in output_dir.glob("*.csv")
    }

    assert set(connection.scalars(select(provinces.c.code))) == CODES
    for table, expected, value_column in (
        (climate_table, climate, "rainfall_mm"),
        (enso_table, enso, "oni"),
    ):
        rows = connection.execute(select(table)).mappings().all()
        synthetic = [row for row in rows if row["is_synthetic"]]
        assert len(synthetic) == len(expected)
        assert {row["data_source"] for row in synthetic} == {SOURCE}
        assert sorted(row[value_column] for row in synthetic) == sorted(
            Decimal(str(row[value_column])) for row in expected
        )
        assert [row["data_source"] for row in rows if not row["is_synthetic"]] == [
            "preserve me"
        ]
    models = connection.execute(select(ModelVersion.__table__)).mappings().all()
    assert len(models) == 2
    assert {model["model_name"] for model in models} == {
        "decision_tree_classifier",
        "knn_regressor",
    }
    assert all(
        model["status"] == "unavailable" and model["metadata"] == {} for model in models
    )
    with (output_dir / "predictions.csv").open(newline="", encoding="utf-8") as stream:
        csv_predictions = list(csv.DictReader(stream))
    rows = connection.execute(select(predictions)).mappings().all()
    synthetic = [row for row in rows if row["is_synthetic"]]
    assert len(synthetic) == len(csv_predictions) == 213
    assert all(
        row["provider"] == "mock" and row["is_synthetic"] == "true"
        for row in csv_predictions
    )
    assert [row["id"] for row in rows if not row["is_synthetic"]] == [real_id]
