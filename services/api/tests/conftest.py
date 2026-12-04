import os
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from dotenv import load_dotenv
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url

from app.core.config import REPO_ROOT, Settings
from app.db.connection import build_engine

API_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(REPO_ROOT / ".env", override=False)
# Tests use the mock provider and no artifacts unless a test opts in; .env serves the dev server.
for _name in ("PREDICTION_PROVIDER", "MODEL_ARTIFACT_DIR", "MODEL_PINNED_SHA256"):
    os.environ.pop(_name, None)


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
