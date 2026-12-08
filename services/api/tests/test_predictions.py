import json
import shutil
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
import test_auth
import test_schema
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from tigaman_climate import classify_spi3

from app.api.v1.public import get_connection
from app.core.config import Settings
from app.db.models import ActivityLog, Prediction
from app.main import create_app
from app.predictions import ProviderUnavailable, SklearnPredictionProvider
from app.seed import generate_observations, seed_database

auth_db = test_auth.auth_db
auth_settings = test_auth.auth_settings
users = test_auth.users
migrated_connection = test_schema.migrated_connection

ADMIN = "/api/v1/admin/predictions"
BODY = {"province": "PH-BIL", "observation_month": "2024-01"}


def test_demo_provider_is_deterministic_and_disagrees_at_expected_rate():
    from app.predictions import MockPredictionProvider, PredictionInputs

    climate, enso = generate_observations()
    oni = {row["observation_month"]: row["oni"] for row in enso}
    inputs = {
        (row["province_code"], row["observation_month"]): PredictionInputs(
            row["spi3"], oni[row["observation_month"]], row["available_at"]
        )
        for row in climate
        if row["spi3"] is not None
    }
    provider = MockPredictionProvider(lambda p, m: inputs[p, m])
    results = []
    for key, observation in inputs.items():
        result = provider.predict(*key)
        assert result == provider.predict(*key)
        assert result.knn_derived_class == classify_spi3(result.knn_predicted_spi3)
        assert result.models_agree == (
            result.decision_tree_class == result.knn_derived_class
        )
        assert result.data_cutoff == observation.available_at.date()
        assert result.is_synthetic and result.provider == "mock"
        assert result.model_versions is None
        results.append(result)
    assert (
        0.10
        <= sum(not result.models_agree for result in results) / len(results)
        <= 0.35
    )


def test_mock_uses_observed_spi3_and_oni():
    from app.predictions import MockPredictionProvider, PredictionInputs

    def predict(spi3, oni):
        inputs = PredictionInputs(
            Decimal(spi3), Decimal(oni), datetime(2025, 1, 10, tzinfo=UTC)
        )
        return MockPredictionProvider(lambda *_: inputs).predict(
            "PH-BIL", date(2024, 12, 1)
        )

    baseline = predict("0", "0")
    assert baseline.forecast_month == date(2025, 1, 1)
    assert baseline.knn_predicted_spi3 != predict("-1", "0").knn_predicted_spi3
    assert baseline.knn_predicted_spi3 != predict("0", "1").knn_predicted_spi3


@pytest.fixture
def client(auth_db, auth_settings):
    app = create_app(auth_settings)
    app.state.engine = auth_db
    app.dependency_overrides[get_connection] = lambda: auth_db
    with TestClient(app, base_url="http://localhost") as client:
        yield client


@pytest.fixture
def seeded(auth_db):
    seed_database(auth_db, *generate_observations())


@pytest.mark.db
def test_latest_history_and_dashboard(client, seeded):
    latest = "/api/v1/predictions/latest"
    rows = client.get(latest).json()["data"]
    assert len(rows) == len({row["province"] for row in rows}) == 6
    assert {row["forecast_month"] for row in rows} == {"2026-01"}
    assert client.get(latest, params={"province": "PH-BIL"}).json()["data"] == [rows[0]]
    assert client.get(latest, params={"province": "unknown"}).status_code == 404

    history = "/api/v1/predictions/history"
    filters = {"province": "PH-BIL", "from": "2023-02", "to": "2023-05", "page_size": 1}
    months = []
    for page in range(1, 5):
        payload = client.get(history, params=filters | {"page": page}).json()
        assert payload["meta"]["total"] == 3
        months.extend(
            row["forecast_month"]
            for row in payload["data"]
            if row["province"] == "PH-BIL"
        )
    assert sorted(months) == ["2023-02", "2023-04", "2023-05"]
    assert client.get(history, params=filters | {"from": "2023-06"}).status_code == 422

    dashboard = "/api/v1/dashboard"
    row = client.get(
        dashboard, params={"province": "PH-BIL", "month": "2023-01"}
    ).json()["data"]
    assert row["prediction"]["forecast_month"] == "2023-02"
    assert row["prediction"]["data_cutoff"] == "2023-02-10"
    missing = client.get(dashboard, params={"province": "PH-BIL", "month": "2023-02"})
    assert missing.json()["data"]["prediction"] is None


@pytest.mark.db
def test_admin_guards(client, users):
    for expected in (401, 403):
        assert client.get(ADMIN).status_code == expected
        assert client.post(f"{ADMIN}/generate", json=BODY).status_code == expected
        if expected == 401:
            assert test_auth.login(client, "viewer").status_code == 200


@pytest.mark.db
def test_admin_generation_persists_and_logs(client, auth_db, seeded, users):
    client.app.state.settings.prediction_provider = "mock"
    assert test_auth.login(client, "admin").status_code == 200
    result = client.post(f"{ADMIN}/generate", json=BODY)
    assert result.status_code == 200
    prediction = result.json()["data"]
    assert prediction["forecast_month"] == "2024-02"
    assert prediction["provider"] == "mock" and prediction["is_synthetic"]
    assert prediction["models_agree"] == (
        prediction["decision_tree"]["class"] == prediction["knn"]["derived_class"]
    )
    log = ActivityLog.__table__
    event = (
        auth_db.execute(select(log).where(log.c.action == "predictions_generate"))
        .mappings()
        .one()
    )
    assert str(event["user_id"]) == users["admin"]
    table = Prediction.__table__
    stored = (
        auth_db.execute(
            select(table).where(table.c.id == event["metadata"]["prediction_id"])
        )
        .mappings()
        .one()
    )
    assert stored["created_by"] == event["user_id"]
    assert float(stored["knn_spi3"]) == prediction["knn"]["spi3"]
    listing = client.get(ADMIN, params={"page_size": 1}).json()
    assert listing["meta"]["total"] == 214 and len(listing["data"]) == 1
    missing = client.post(
        f"{ADMIN}/generate", json=BODY | {"observation_month": "2023-02"}
    )
    assert missing.status_code == 422
    assert auth_db.scalar(select(func.count()).select_from(table)) == 214


@pytest.mark.db
def test_sklearn_is_unavailable_and_never_persists_mock(client, auth_db, seeded, users):
    client.app.state.settings.prediction_provider = "sklearn"
    assert test_auth.login(client, "admin").status_code == 200
    status = client.get("/api/v1/models/status").json()["data"]
    assert status["status"] == "unavailable"
    assert status["reason"] == "no trained artifacts in MODEL_ARTIFACT_DIR"
    result = client.post(f"{ADMIN}/generate", json=BODY)
    assert result.status_code == 503
    assert result.json()["error"]["code"] == "PROVIDER_UNAVAILABLE"
    assert auth_db.scalar(select(func.count()).select_from(Prediction)) == 213


@pytest.mark.db
def test_mock_model_status_marks_provider_and_response_synthetic(client):
    response = client.get("/api/v1/models/status")
    assert response.status_code == 200
    payload = response.json()
    assert payload["data"]["provider"] == "mock"
    assert payload["meta"]["is_synthetic"] is True
    assert payload["data"]["provider_is_synthetic"] is True


@pytest.mark.db
def test_dashboard_includes_one_prediction_per_province_for_next_month(client, seeded):
    path = "/api/v1/dashboard"
    payload = client.get(path, params={"month": "2025-12"}).json()
    data = payload["data"]
    assert data["prediction"] is None
    predictions = data["predictions"]
    assert len(predictions) == 6
    assert {row["province"] for row in predictions} == {
        "PH-BIL",
        "PH-EAS",
        "PH-LEY",
        "PH-NSA",
        "PH-SLE",
        "PH-WSA",
    }
    assert {row["forecast_month"] for row in predictions} == {"2026-01"}
    selected = client.get(path, params={"month": "2025-12", "province": "PH-BIL"})
    assert selected.json()["data"]["prediction"] == predictions[0]
    assert (
        client.get(path, params={"month": "2000-01"}).json()["data"]["predictions"]
        == []
    )


BUNDLE = Path(__file__).resolve().parents[1] / "models" / "tigaman-v1"


@pytest.mark.skipif(
    not (BUNDLE / "model_metadata.json").exists(), reason="no local model bundle"
)
def test_sklearn_provider_matches_bundle_expected_outputs():
    """Reviewed sample features through the provider give the bundle's own expected outputs."""
    settings = Settings(
        _env_file=None, prediction_provider="sklearn", model_artifact_dir=BUNDLE
    )
    samples = json.loads((BUNDLE / "inference_sample.json").read_text(encoding="utf-8"))
    expected = json.loads(
        (BUNDLE / "inference_expected.json").read_text(encoding="utf-8")
    )
    for sample, want in zip(samples, expected, strict=True):
        features = {
            k: v
            for k, v in sample.items()
            if k not in ("forecast_month", "data_cutoff")
        }
        provider = SklearnPredictionProvider(settings, lambda *_, f=features: f)
        got = provider.predict(sample["province_id"], date(2026, 10, 1))
        assert got.decision_tree_class == want["decision_tree_class"]
        assert abs(float(got.knn_predicted_spi3) - want["knn_predicted_spi3"]) < 0.001
        assert got.is_synthetic is False and got.provider == "sklearn"


BUNDLE_H2 = BUNDLE.with_name("tigaman-v1-h2")


@pytest.mark.skipif(
    not (BUNDLE_H2 / "model_metadata.json").exists(), reason="no local 2-month bundle"
)
def test_h2_provider_forecasts_two_months_after_the_data_month():
    settings = Settings(
        _env_file=None,
        prediction_provider="sklearn",
        model_artifact_dir=BUNDLE,
        model_h2_artifact_dir=BUNDLE_H2,
    )
    sample = json.loads(
        (BUNDLE_H2 / "inference_sample.json").read_text(encoding="utf-8")
    )[0]
    want = json.loads(
        (BUNDLE_H2 / "inference_expected.json").read_text(encoding="utf-8")
    )[0]
    features = {
        k: v for k, v in sample.items() if k not in ("forecast_month", "data_cutoff")
    }
    got = SklearnPredictionProvider(settings, lambda *_: features, horizon=2).predict(
        sample["province_id"], date(2026, 10, 1)
    )
    assert got.forecast_month == date(2026, 12, 1) and got.data_cutoff == date(
        2026, 10, 31
    )
    assert got.provider == "sklearn-h2"
    assert got.decision_tree_class == want["decision_tree_class"]
    assert abs(float(got.knn_predicted_spi3) - want["knn_predicted_spi3"]) < 0.001


def test_h2_provider_unavailable_without_its_bundle_dir():
    with pytest.raises(ProviderUnavailable):
        SklearnPredictionProvider(
            Settings(_env_file=None, model_h2_artifact_dir=None), horizon=2
        )


@pytest.mark.skipif(
    not (BUNDLE / "model_metadata.json").exists(), reason="no local model bundle"
)
def test_sklearn_provider_refuses_bundle_that_fails_self_test(tmp_path):
    bundle = tmp_path / "bundle"
    shutil.copytree(BUNDLE, bundle)
    path = bundle / "inference_expected.json"
    expected = json.loads(path.read_text(encoding="utf-8"))
    expected[0]["decision_tree_class"] = (expected[0]["decision_tree_class"] + 1) % 4
    path.write_text(json.dumps(expected), encoding="utf-8")
    settings = Settings(
        _env_file=None, prediction_provider="sklearn", model_artifact_dir=bundle
    )
    status = SklearnPredictionProvider(settings).status()
    assert status.status == "unavailable"
    assert "self-test failed" in status.reason


@pytest.mark.skipif(
    not (BUNDLE / "model_metadata.json").exists(), reason="no local model bundle"
)
def test_sklearn_provider_refuses_model_that_differs_from_pin():
    settings = Settings(
        _env_file=None,
        prediction_provider="sklearn",
        model_artifact_dir=BUNDLE,
        model_pinned_sha256={"knn_regressor.joblib": "0" * 64},
    )
    status = SklearnPredictionProvider(settings).status()
    assert status.status == "unavailable"
    assert "pinned SHA-256" in status.reason
