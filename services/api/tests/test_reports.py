import csv
import json
from collections import Counter
from contextlib import nullcontext
from io import StringIO
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from alembic import command
from app.core.config import Settings
from app.core.report_csv import report_csv
from app.core.responses import ResponseMeta
from app.db.models import ClimateRecord
from app.main import create_app
from app.seed import generate_observations, seed_database

pytestmark = pytest.mark.db
FILTERS = {"from": "2025-01", "to": "2025-03", "province": "PH-LEY"}
EXPORT = "/api/v1/reports/export"


@pytest.fixture(scope="module")
def seeded_api(migration_db):
    config, connection = migration_db
    command.upgrade(config, "head")
    seed_database(connection, *generate_observations())
    app = create_app(Settings(_env_file=None))
    app.state.engine = SimpleNamespace(connect=lambda: nullcontext(connection))
    with TestClient(app) as client:
        yield client, connection


def csv_rows(body):
    body = "".join(
        line for line in body.splitlines(keepends=True) if not line.startswith("#")
    )
    return list(csv.DictReader(StringIO(body)))


def flatten(record, prefix=""):
    result = {}
    for name, value in record.items():
        key = prefix + name
        if isinstance(value, dict):
            result.update(flatten(value, key + "."))
        elif value is None and key == "model_versions":
            result.update({"model_versions.dt": "", "model_versions.knn": ""})
        else:
            result[key] = (
                ""
                if value is None
                else (json.dumps(value) if isinstance(value, bool) else str(value))
            )
    return result


@pytest.mark.parametrize(
    ("kind", "json_path"),
    [("climate", "climate"), ("predictions", "predictions/history")],
)
def test_report_matches_public_json(seeded_api, kind, json_path):
    client, _ = seeded_api
    expected = client.get(f"/api/v1/{json_path}", params=FILTERS).json()
    response = client.get(EXPORT, params=FILTERS | {"type": kind, "format": "csv"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert response.headers["content-disposition"] == (
        f'attachment; filename="tigaman-{kind}-2025-01-2025-03.csv"'
    )
    assert response.text.startswith("# generated_at: ")
    assert "# synthetic: true" in response.text
    assert "# Demonstration data; not an official forecast." in response.text
    assert (
        f"# data_sources: {json.dumps(expected['meta']['data_sources'])}"
        in response.text
    )
    assert expected["data"]
    assert csv_rows(response.text) == [flatten(row) for row in expected["data"]]


def test_summary_counts_by_month(seeded_api):
    client, _ = seeded_api
    filters = FILTERS | {"province": None}
    filters.pop("province")
    climate = client.get("/api/v1/climate", params=filters).json()["data"]
    expected = {}
    for row in climate:
        counts = expected.setdefault(row["observation_month"], Counter())
        counts[row["drought_class"]] += 1
    response = client.get(EXPORT, params=filters | {"type": "summary"})
    assert response.status_code == 200
    assert csv_rows(response.text) == [
        {"month": month, "missing": str(counts[None])}
        | {str(category): str(counts[category]) for category in range(4)}
        for month, counts in expected.items()
    ]


@pytest.mark.parametrize("prefix", ["=", "+", "-", "@", "\t"])
def test_report_escapes_text_cells_but_keeps_negative_numbers(seeded_api, prefix):
    client, connection = seeded_api
    with connection.begin_nested() as savepoint:
        source = prefix + "demo"
        connection.execute(
            update(ClimateRecord).values(data_source=source, spi3=-1.5, drought_class=2)
        )
        response = client.get(EXPORT, params=FILTERS | {"type": "climate"})
        assert response.status_code == 200
        assert all(
            row["data_source"] == "'" + source and row["spi3"] == "-1.5"
            for row in csv_rows(response.text)
        )
        savepoint.rollback()


def test_report_rejects_unknown_type(seeded_api):
    client, _ = seeded_api
    response = client.get(EXPORT, params=FILTERS | {"type": "other"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_real_data_csv_is_not_labelled_demonstration():
    meta = ResponseMeta(is_synthetic=False, data_sources=["CHIRPS v3.0"])
    text = "".join(report_csv(meta, {}, ["a"], [[1]]))
    assert "Demonstration" not in text and "synthetic" not in text
    assert "# Research prototype output; not an official forecast." in text
