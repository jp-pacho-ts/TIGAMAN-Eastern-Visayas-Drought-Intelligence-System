import os
from datetime import UTC, datetime, timedelta
from http.cookies import SimpleCookie

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_schema import migrated_connection  # noqa: F401

from app.core.config import Settings
from app.db.models import ActivityLog, User
from app.main import create_app

PREFIX = "/api/v1"
COOKIE = "tigaman_session"
PASSWORD = "test-only password"


@pytest.fixture
def auth_settings():
    return Settings(
        _env_file=None,
        database_url=None,
        jwt_secret=os.urandom(32).hex(),
        jwt_ttl_minutes=30,
    )


@pytest.fixture
def auth_db(request):
    connection = request.getfixturevalue("migrated_connection")
    with connection.begin_nested() as transaction:
        yield connection
        transaction.rollback()


@pytest.fixture
def client(auth_db, auth_settings):
    app = create_app(auth_settings)
    app.state.engine = auth_db
    with TestClient(app, base_url="http://localhost") as client:
        yield client


@pytest.fixture
def users(auth_db):
    from argon2 import PasswordHasher

    password_hash = PasswordHasher().hash(PASSWORD)
    with Session(bind=auth_db, join_transaction_mode="create_savepoint") as session:
        users = {
            role: User(
                email=f"{role}@example.invalid",
                display_name=role.title(),
                role="admin" if role == "admin" else "viewer",
                is_active=role != "inactive",
                password_hash=password_hash,
            )
            for role in ("viewer", "admin", "inactive")
        }
        session.add_all(users.values())
        session.flush()
        identities = {role: str(user.id) for role, user in users.items()}
        session.commit()
    return identities


def login(client, role="viewer", password=PASSWORD):
    return client.post(
        f"{PREFIX}/auth/login",
        json={"email": f"{role}@example.invalid", "password": password},
    )


@pytest.mark.parametrize("secret", [None, "too short"])
def test_auth_fails_closed(auth_settings, secret):
    from pydantic import SecretStr

    auth_settings.jwt_secret = SecretStr(secret) if secret is not None else None
    with TestClient(create_app(auth_settings)) as client:
        responses = [
            login(client),
            client.get(f"{PREFIX}/auth/me"),
            client.post(f"{PREFIX}/auth/logout"),
        ]
    for response in responses:
        assert response.status_code == 500
        assert response.json()["error"]["code"] == "AUTH_MISCONFIGURED"


@pytest.mark.db
@pytest.mark.parametrize(
    ("host", "secure"), [("http://localhost", False), ("https://api.test", True)]
)
def test_login_and_me(client, users, auth_settings, host, secure):
    import jwt

    client.base_url = host
    expected = {
        "id": users["viewer"],
        "email": "viewer@example.invalid",
        "display_name": "Viewer",
        "role": "viewer",
    }
    response = login(client, "VIEWER")
    assert response.status_code == 200
    assert response.json()["data"] == {"user": expected}
    assert set(response.json()) == {"data", "meta"}
    cookie = SimpleCookie(response.headers["set-cookie"])[COOKIE]
    assert cookie["httponly"]
    assert cookie["samesite"] == "lax"
    assert cookie["path"] == "/"
    assert cookie["max-age"] == "1800"
    assert bool(cookie["secure"]) == secure
    claims = jwt.decode(
        cookie.value, auth_settings.jwt_secret.get_secret_value(), algorithms=["HS256"]
    )
    assert claims == {
        "sub": expected["id"],
        "role": "viewer",
        "iat": claims["iat"],
        "exp": claims["exp"],
    }
    assert claims["exp"] - claims["iat"] == 1800
    assert client.get(f"{PREFIX}/auth/me").json()["data"] == {"user": expected}


@pytest.mark.db
def test_credential_failures_and_audit(client, users, auth_db):
    responses = [
        login(client, password="incorrect"),
        login(client, "unknown"),
        login(client, "inactive"),
    ]
    assert {response.status_code for response in responses} == {401}
    assert responses[0].json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert all(response.json() == responses[0].json() for response in responses)
    assert all("set-cookie" not in response.headers for response in responses)
    assert login(client).status_code == 200
    response = client.post(f"{PREFIX}/auth/logout")
    assert response.status_code == 200
    assert SimpleCookie(response.headers["set-cookie"])[COOKIE]["max-age"] == "0"
    assert COOKIE not in client.cookies
    rows = auth_db.execute(
        select(
            ActivityLog.action,
            ActivityLog.user_id,
            ActivityLog.metadata_json.label("metadata_json"),
        ).order_by(ActivityLog.id)
    ).all()
    assert [row.action for row in rows] == ["login_failure"] * 3 + [
        "login_success",
        "logout",
    ]
    assert rows[1].user_id is None
    for row, email in zip(rows[:3], ("viewer", "unknown", "inactive"), strict=True):
        assert row.metadata_json == {"email": f"{email}@example.invalid"}
    assert (
        str(rows[0].user_id)
        == str(rows[3].user_id)
        == str(rows[4].user_id)
        == users["viewer"]
    )


@pytest.mark.db
def test_admin_guard(client, users, auth_db):
    ping = f"{PREFIX}/admin/ping"
    assert client.get(ping).json()["error"]["code"] == "UNAUTHORIZED"
    assert login(client).status_code == 200
    response = client.get(ping)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert login(client, "admin").status_code == 200
    assert client.get(ping).status_code == 200

    with Session(bind=auth_db, join_transaction_mode="create_savepoint") as session:
        admin = session.get(User, users["admin"])
        admin.role = "viewer"
        session.commit()
    assert client.get(ping).status_code == 403


@pytest.mark.db
def test_invalid_tokens(client, users, auth_settings):
    import jwt

    response = client.get(f"{PREFIX}/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert login(client).status_code == 200
    header, payload, signature = client.cookies[COOKIE].split(".")
    wrong_signature = ("A" if signature[0] != "A" else "B") + signature[1:]
    expired = jwt.encode(
        {
            "sub": users["viewer"],
            "role": "viewer",
            "iat": datetime.now(UTC) - timedelta(minutes=2),
            "exp": datetime.now(UTC) - timedelta(minutes=1),
        },
        auth_settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    client.cookies.clear()
    for token in (f"{header}.{payload}.{wrong_signature}", expired):
        response = client.get(
            f"{PREFIX}/auth/me", headers={"Cookie": f"{COOKIE}={token}"}
        )
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.db
def test_rate_limit(client, users, monkeypatch):
    from app.core import auth

    now = 1000
    monkeypatch.setattr(auth, "monotonic", lambda: now)
    for _ in range(5):
        assert login(client, password="incorrect").status_code == 401
    response = login(client, "VIEWER")
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "RATE_LIMITED"
    assert login(client, "admin").status_code == 200
    now += 900
    assert login(client).status_code == 200


@pytest.mark.db
def test_admin_cli_creates_and_updates(auth_db, monkeypatch):
    import sys

    from argon2 import PasswordHasher

    from app import create_admin

    monkeypatch.setattr(create_admin, "build_engine", lambda *_: auth_db)
    monkeypatch.setattr(auth_db, "dispose", lambda: None, raising=False)
    for email, name in [
        ("new@example.invalid", "Initial"),
        ("NEW@example.invalid", "Updated"),
    ]:
        monkeypatch.setattr(
            sys,
            "argv",
            ["tigaman-create-admin", "--email", email, "--display-name", name],
        )
        prompts = iter([PASSWORD, PASSWORD])
        monkeypatch.setattr(
            create_admin, "getpass", lambda _, prompts=prompts: next(prompts)
        )
        create_admin.main()

    with Session(auth_db) as session:
        user = session.scalars(select(User)).one()
        assert user.role == "admin"
        assert user.display_name == "Updated"
        assert PasswordHasher().verify(user.password_hash, PASSWORD)


@pytest.mark.db
def test_admin_activity_is_filtered_paginated_and_password_free(client, users, auth_db):
    path = f"{PREFIX}/admin/activity"
    assert client.get(path).status_code == 401
    assert login(client).status_code == 200
    assert client.get(path).status_code == 403

    assert login(client, "viewer", password="wrong test password").status_code == 401
    assert login(client, "missing", password="wrong test password").status_code == 401
    assert login(client, "admin").status_code == 200

    params = {"action": "login_failure", "page_size": 1}
    response = client.get(path, params=params)
    assert response.status_code == 200
    newest = response.json()
    older = client.get(path, params=params | {"page": 2}).json()
    assert newest["meta"]["total"] == older["meta"]["total"] == 2
    assert len(newest["data"]) == len(older["data"]) == 1
    first, second = newest["data"][0], older["data"][0]
    assert (first["created_at"], first["id"]) > (second["created_at"], second["id"])
    assert first["action"] == second["action"] == "login_failure"
    assert first["user_email"] is None
    assert second["user_email"] == "viewer@example.invalid"
    assert first["metadata"] == {"email": "missing@example.invalid"}
    assert second["metadata"] == {"email": "viewer@example.invalid"}
    assert client.get(path, params=params | {"page": 3}).json()["data"] == []
    assert client.get(path).json()["meta"]["total"] == 4

    auth_db.execute(
        ActivityLog.__table__.insert().values(
            action="legacy_login_failure",
            metadata={
                "password": "test-only value",
                "details": [{"PasswordHash": "test-only hash", "attempt": 1}],
            },
        )
    )
    legacy = client.get(path, params={"action": "legacy_login_failure"}).json()
    assert legacy["data"][0]["metadata"] == {"details": [{"attempt": 1}]}
