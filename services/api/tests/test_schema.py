import os
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.core.config import Settings
from app.db.connection import build_engine
from app.db.models import Base

pytestmark = pytest.mark.db
API_ROOT = Path(__file__).resolve().parents[1]
TABLES = {
    "provinces",
    "climate_records",
    "enso_records",
    "model_versions",
    "predictions",
    "users",
    "activity_logs",
    "ingestion_runs",
}
MONTH = date(2025, 1, 1)
ISSUED_AT = datetime(2025, 1, 1, tzinfo=UTC)


@pytest.fixture(scope="module")
def migration_db():
    dsn = os.environ.get("TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("TEST_DATABASE_URL is unset")
    url = make_url(dsn)
    if (
        url.drivername != "postgresql+psycopg"
        or url.database != "tigaman_test"
        or url.host not in {"localhost", "127.0.0.1", "::1"}
        or url.query
    ):
        pytest.fail("TEST_DATABASE_URL must point to local tigaman_test via psycopg")

    settings = Settings(_env_file=None, database_url=dsn)
    engine = build_engine(settings.database_url, settings.libpq_dir)
    assert engine is not None
    try:
        with engine.connect() as connection, connection.begin() as transaction:
            assert (
                connection.scalar(text("SELECT current_database()")) == "tigaman_test"
            )
            assert connection.scalar(text("SELECT current_schema()")) == "public"
            assert set(inspect(connection).get_table_names()) <= {"alembic_version"}, (
                "tigaman_test must have no application tables"
            )
            assert not MigrationContext.configure(connection).get_current_heads(), (
                "tigaman_test must be at Alembic base"
            )
            config = Config(str(API_ROOT / "alembic.ini"))
            config.attributes["connection"] = connection
            yield config, connection
            transaction.rollback()
    finally:
        engine.dispose()


def test_migration_round_trip(migration_db):
    config, connection = migration_db
    with connection.begin_nested():
        command.upgrade(config, "head")
        assert set(inspect(connection).get_table_names()) == TABLES | {
            "alembic_version"
        }
        command.downgrade(config, "base")
        assert set(inspect(connection).get_table_names()) <= {"alembic_version"}
        command.upgrade(config, "head")
        assert set(inspect(connection).get_table_names()) == TABLES | {
            "alembic_version"
        }
        command.check(config)


@pytest.fixture(scope="module")
def migrated_connection(migration_db):
    config, connection = migration_db
    command.upgrade(config, "head")
    return connection


@pytest.fixture
def db(migrated_connection):
    transaction = migrated_connection.begin_nested()
    try:
        yield migrated_connection
    finally:
        transaction.rollback()


def insert(db, table_name, **values):
    table = Base.metadata.tables[table_name]
    return db.scalar(table.insert().values(**values).returning(table.c.id))


@pytest.fixture
def rows(db):
    province = {"name": "Demo Province", "code": "0000000000"}
    province_id = insert(db, "provinces", **province)
    user = {
        "email": "demo@example.invalid",
        "display_name": "Demo",
        "password_hash": "test",
    }
    user_id = insert(db, "users", **user)
    observation = {
        "observation_month": MONTH,
        "data_source": "constraint test",
        "is_synthetic": True,
        "available_at": ISSUED_AT,
    }
    return {
        "provinces": province,
        "users": user,
        "climate_records": dict(
            observation,
            province_id=province_id,
            rainfall_mm=1,
            spi3=-1,
            drought_class=1,
        ),
        "enso_records": dict(observation, oni=0, enso_phase="neutral"),
        "model_versions": {
            "model_name": "demo",
            "algorithm": "decision_tree",
            "version": "1",
            "status": "registered",
        },
        "predictions": {
            "province_id": province_id,
            "forecast_month": MONTH,
            "issued_at": ISSUED_AT,
            "data_cutoff": MONTH,
            "decision_tree_class": 1,
            "knn_spi3": -1,
            "knn_derived_class": 1,
            "models_agree": True,
            "provider": "mock",
            "is_synthetic": True,
        },
        "ingestion_runs": {
            "filename": "demo.csv",
            "status": "validated",
            "total": 1,
            "accepted": 1,
            "rejected": 0,
            "created_by": user_id,
        },
    }


@pytest.mark.parametrize(
    ("table", "constraint", "invalid"),
    [
        (
            "climate_records",
            "ck_climate_month_start",
            {"observation_month": date(2025, 1, 2)},
        ),
        ("climate_records", "ck_climate_rainfall", {"rainfall_mm": -1}),
        ("climate_records", "ck_climate_spi3", {"spi3": 5.001}),
        ("climate_records", "ck_climate_drought_class", {"drought_class": 4}),
        (
            "climate_records",
            "ck_climate_spi3_class_nullity",
            {"spi3": None, "drought_class": 0},
        ),
        ("climate_records", "ck_climate_spi3_class_nullity", {"drought_class": None}),
        (
            "enso_records",
            "ck_enso_month_start",
            {"observation_month": date(2025, 1, 2)},
        ),
        ("enso_records", "ck_enso_phase", {"enso_phase": "unknown"}),
        ("model_versions", "ck_model_version_status", {"status": "unknown"}),
        ("predictions", "ck_predictions_models_agree", {"models_agree": False}),
        ("predictions", "ck_predictions_models_agree", {"knn_derived_class": 2}),
        (
            "users",
            "ck_users_role",
            {"email": "other@example.invalid", "role": "unknown"},
        ),
        ("ingestion_runs", "ck_ingestion_status", {"status": "unknown"}),
    ],
    ids=[
        "climate-month",
        "rainfall",
        "spi3",
        "drought-class",
        "class-without-spi3",
        "spi3-without-class",
        "enso-month",
        "enso-phase",
        "model-status",
        "agreement-false",
        "agreement-true",
        "user-role",
        "ingestion-status",
    ],
)
def test_check_constraint(db, rows, table, constraint, invalid):
    with pytest.raises(IntegrityError) as caught:
        insert(db, table, **(rows[table] | invalid))
    assert caught.value.orig.sqlstate == "23514"
    assert caught.value.orig.diag.constraint_name == constraint


@pytest.mark.parametrize(
    ("table", "constraint", "changes"),
    [
        ("provinces", "uq_provinces_name", {"code": "0000000001"}),
        ("provinces", "uq_provinces_code", {"name": "Another Province"}),
        ("users", "uq_users_email", {"email": "DEMO@example.invalid"}),
        ("climate_records", "uq_climate_province_month_synthetic", {}),
        ("enso_records", "uq_enso_month_synthetic", {}),
        ("model_versions", "uq_model_name_version", {}),
    ],
    ids=[
        "province-name",
        "province-code",
        "user-email",
        "climate-key",
        "enso-key",
        "model-key",
    ],
)
def test_unique_constraint(db, rows, table, constraint, changes):
    if table not in {"users", "provinces"}:
        insert(db, table, **rows[table])
    with pytest.raises(IntegrityError) as caught:
        insert(db, table, **(rows[table] | changes))
    assert caught.value.orig.sqlstate == "23505"
    assert caught.value.orig.diag.constraint_name == constraint


@pytest.mark.parametrize("table", ["climate_records", "enso_records"])
def test_observation_keys_allow_both_source_types(db, rows, table):
    insert(db, table, **rows[table])
    insert(db, table, **(rows[table] | {"is_synthetic": False}))


def test_prediction_allows_missing_model_versions(db, rows):
    assert insert(db, "predictions", **rows["predictions"]) is not None


def test_climate_allows_missing_spi3_and_class(db, rows):
    assert (
        insert(
            db,
            "climate_records",
            **(rows["climate_records"] | {"spi3": None, "drought_class": None}),
        )
        is not None
    )
