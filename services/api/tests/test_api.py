import asyncio
from datetime import datetime, timedelta
from unittest.mock import MagicMock

import httpx
import pytest
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.main import create_app


def request(app, method, path, **kwargs):
    async def send():
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(send())


def test_settings_read_dotenv_with_environment_override(tmp_path, monkeypatch):
    settings_file = tmp_path / "settings.env"
    settings_file.write_text(
        "CORS_ORIGINS=http://localhost:3000, http://localhost:3001\n"
        "JWT_TTL_MINUTES=60\nAPI_BASE_URL=http://localhost:8000\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    monkeypatch.delenv("API_BASE_URL", raising=False)
    monkeypatch.setenv("JWT_TTL_MINUTES", "120")

    settings = Settings(_env_file=settings_file)

    assert settings.cors_origins == ["http://localhost:3000", "http://localhost:3001"]
    assert settings.jwt_ttl_minutes == 120
    assert settings.api_base_url == "http://localhost:8000"


@pytest.fixture
def settings():
    return Settings(_env_file=None, database_url=None, cors_origins=["http://localhost:3001"])


@pytest.fixture
def app(settings):
    app = create_app(settings)

    @app.get("/test/validation")
    def validation(count: int):
        return count

    @app.get("/test/failure")
    def failure():
        raise RuntimeError("private error detail")

    return app


@pytest.mark.parametrize("database", ["ok", "unavailable"])
def test_health_returns_database_status_in_success_envelope(settings, monkeypatch, database):
    engine = MagicMock()
    if database == "unavailable":
        engine.connect.side_effect = OperationalError(None, None, Exception("DB down"))
    monkeypatch.setattr("app.db.connection.create_engine", lambda *args, **kwargs: engine)
    settings.database_url = "postgresql+psycopg://localhost/tigaman"

    response = request(create_app(settings), "GET", "/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"data", "meta"}
    assert body["data"] == {"version": "0.1.0", "database": database}
    meta = body["meta"]
    assert set(meta) == {"generated_at", "is_synthetic", "data_sources"}
    assert datetime.fromisoformat(meta["generated_at"]).utcoffset() == timedelta(0)
    assert meta["is_synthetic"] is False
    assert meta["data_sources"] == []


def test_health_without_database_url(app):
    response = request(app, "GET", "/api/v1/health")
    assert response.status_code == 200
    assert response.json()["data"]["database"] == "unavailable"


def test_validation_error_uses_error_envelope(app):
    response = request(app, "GET", "/test/validation", params={"count": "private input"})
    assert response.status_code == 422
    body = response.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"][0]["loc"] == ["query", "count"]
    assert "private input" not in response.text


def test_missing_route_uses_error_envelope(app):
    response = request(app, "GET", "/api/v1/missing")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "NOT_FOUND", "message": "Not Found"}}


def test_unexpected_error_uses_error_envelope(app):
    response = request(app, "GET", "/test/failure")
    assert response.status_code == 500
    assert response.json() == {
        "error": {"code": "INTERNAL_SERVER_ERROR", "message": "Internal Server Error"},
    }


@pytest.mark.parametrize(
    ("origin", "status"),
    [("http://localhost:3001", 200), ("https://other.example", 400)],
)
def test_cors_allows_only_configured_origins(app, origin, status):
    response = request(
        app,
        "OPTIONS",
        "/api/v1/health",
        headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
    )
    assert response.status_code == status
    assert response.headers.get("access-control-allow-origin") == (origin if status == 200 else None)
