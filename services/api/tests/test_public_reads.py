from contextlib import nullcontext
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from tigaman_climate import class_label, classify_spi3

from alembic import command
from app.core.config import Settings
from app.db.models import ClimateRecord, Province
from app.main import create_app
from app.seed import generate_observations, seed_database

pytestmark = pytest.mark.db


@pytest.fixture(scope="module")
def client(migration_db):
    config, connection = migration_db
    command.upgrade(config, "head")
    seed_database(connection, *generate_observations())
    app = create_app(
        Settings(_env_file=None, database_url=None, prediction_provider="sklearn")
    )
    app.state.engine = SimpleNamespace(connect=lambda: nullcontext(connection))
    with TestClient(app) as client:
        yield client


def test_provinces(client):
    response = client.get("/api/v1/provinces")
    assert response.status_code == 200
    assert {p["code"] for p in response.json()["data"]} == {
        "PH-BIL",
        "PH-EAS",
        "PH-LEY",
        "PH-NSA",
        "PH-WSA",
        "PH-SLE",
    }
    assert all(p["name"] for p in response.json()["data"])
    assert response.json()["meta"]["data_sources"] == []


def test_climate_filters_and_pagination(client):
    params = {"province": "PH-LEY", "from": "2025-01", "to": "2025-12", "page_size": 5}
    expected_months = [f"2025-{month:02}" for month in range(1, 13)]
    months = []
    for page in (1, 2, 3, 4):
        response = client.get("/api/v1/climate", params=params | {"page": page})
        assert response.status_code == 200
        payload = response.json()
        assert payload["meta"]["total"] == 12
        assert payload["meta"]["is_synthetic"] == (page < 4)
        rows = payload["data"]
        assert len(rows) == [5, 5, 2, 0][page - 1]
        assert payload["meta"]["data_sources"] == sorted(
            {r["data_source"] for r in rows}
        )
        for row in rows:
            assert row["province"] == "PH-LEY"
            drought_class = classify_spi3(row["spi3"])
            assert row["drought_class"] == drought_class
            assert row["drought_label"] == class_label(drought_class)
            months.append(row["observation_month"])
    assert months == expected_months


@pytest.mark.parametrize(
    ("path", "query", "status", "code"),
    [
        ("climate", "from=2025-13&to=2025-12", 422, "VALIDATION_ERROR"),
        ("climate", "from=2025-12&to=2025-01", 422, "VALIDATION_ERROR"),
        ("climate", "from=2025-01&to=2025-12&page_size=1001", 422, "VALIDATION_ERROR"),
        ("climate", "from=2025-01&to=2025-12&page=0", 422, "VALIDATION_ERROR"),
        ("climate", "from=2025-01&to=2025-12&province=unknown", 404, "NOT_FOUND"),
        ("enso", "from=0000-01&to=2025-02", 422, "VALIDATION_ERROR"),
        ("enso", "from=2025-02&to=2025-01", 422, "VALIDATION_ERROR"),
        ("dashboard", "month=2025-1", 422, "VALIDATION_ERROR"),
        ("dashboard", "province=unknown", 404, "NOT_FOUND"),
    ],
)
def test_public_errors(client, path, query, status, code):
    response = client.get(f"/api/v1/{path}?{query}")
    assert response.status_code == status
    assert response.json()["error"]["code"] == code


def test_enso_month_range(client):
    response = client.get("/api/v1/enso?from=2025-02&to=2025-03")
    assert response.status_code == 200
    data = response.json()
    assert [row["month"] for row in data["data"]] == ["2025-02", "2025-03"]
    assert data["meta"]["is_synthetic"]
    assert data["meta"]["data_sources"] == sorted(
        {r["data_source"] for r in data["data"]}
    )


def test_dashboard_latest_and_regional_counts(client):
    response = client.get("/api/v1/dashboard")
    assert response.status_code == 200
    dashboard = response.json()["data"]
    assert dashboard["month"] == dashboard["latest_available_month"] == "2025-12"
    assert len(dashboard["available_months"]) == 36
    assert dashboard["enso"]["month"] == "2025-12"
    assert dashboard["prediction"] is None
    records = dashboard["climate"]
    assert len(records) == 6
    classes = [record["drought_class"] for record in records]
    assert dashboard["regional_summary"] == {
        str(category) if category is not None else "missing": classes.count(category)
        for category in (0, 1, 2, 3, None)
    }
    assert set(dashboard) == {
        "month",
        "latest_available_month",
        "available_months",
        "enso",
        "prediction",
        "predictions",
        "predictions_2_months",
        "climate",
        "regional_summary",
    }
    assert set(records[0]) == {
        "province",
        "observation_month",
        "rainfall_mm",
        "spi3",
        "drought_class",
        "drought_label",
        "is_synthetic",
        "data_source",
        "available_at",
    }

    selected = client.get("/api/v1/dashboard?province=PH-LEY").json()["data"]
    assert selected["regional_summary"] == dashboard["regional_summary"]
    assert selected["climate"] == [
        record for record in records if record["province"] == "PH-LEY"
    ]


def test_models(client):
    response = client.get("/api/v1/models/status")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["provider"] == "sklearn"
    assert data["provider_is_synthetic"] is False
    assert response.json()["meta"]["is_synthetic"] is False
    assert {m["model_name"] for m in data["model_versions"]} == {
        "decision_tree_classifier",
        "knn_regressor",
    }
    assert all(m["status"] == "unavailable" for m in data["model_versions"])
    response = client.get("/api/v1/models/evaluation")
    assert response.status_code == 200
    assert response.json()["data"] == {
        "status": "unavailable",
        "decision_tree": None,
        "knn": None,
        "test_period": None,
        "n_test": None,
        "models_agree_rate": None,
        "baselines": [],
    }


def test_dashboard_counts_an_absent_province(client, migration_db):
    _, connection = migration_db
    month = date(2025, 12, 1)
    climate = ClimateRecord.__table__
    biliran_id = connection.scalar(select(Province.id).where(Province.code == "PH-BIL"))

    before = client.get("/api/v1/dashboard?month=2025-12").json()["data"]
    record = next(row for row in before["climate"] if row["province"] == "PH-BIL")
    savepoint = connection.begin_nested()
    try:
        connection.execute(
            climate.delete().where(
                climate.c.observation_month == month,
                climate.c.province_id == biliran_id,
            )
        )
        response = client.get("/api/v1/dashboard?month=2025-12")
        assert response.status_code == 200
        dashboard = response.json()["data"]
        assert len(dashboard["climate"]) == 5
        expected = before["regional_summary"].copy()
        if record["drought_class"] is not None:
            expected[str(record["drought_class"])] -= 1
            expected["missing"] += 1
        assert dashboard["regional_summary"] == expected
        assert sum(dashboard["regional_summary"].values()) == 6
    finally:
        savepoint.rollback()


def test_climate_accepts_page_size_of_1000(client):
    response = client.get(
        "/api/v1/climate",
        params={"from": "2025-01", "to": "2025-12", "page_size": 1000},
    )
    assert response.status_code == 200
