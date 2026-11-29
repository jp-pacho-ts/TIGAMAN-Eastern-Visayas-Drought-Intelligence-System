from datetime import UTC, date, datetime

import pytest
import test_auth
from sqlalchemy import insert, select
from test_auth import login
from tigaman_climate import classify_spi3

from app.db.models import ActivityLog, ClimateRecord, IngestionRun, Province

auth_db = test_auth.auth_db
auth_settings = test_auth.auth_settings
client = test_auth.client
migrated_connection = test_auth.migrated_connection
users = test_auth.users

pytestmark = pytest.mark.db
BASE = "/api/v1/admin"
HEADER = "province_code,observation_month,rainfall_mm,spi3,data_source,drought_class\n"


def validate(client, content):
    return client.post(
        f"{BASE}/datasets/validate", files={"file": ("test.csv", content)}
    )


def import_run(client, run_id, **options):
    return client.post(
        f"{BASE}/datasets/import", json={"ingestion_run_id": run_id, **options}
    )


@pytest.fixture
def province(auth_db):
    return auth_db.scalar(
        insert(Province).values(name="Leyte", code="PH-LEY").returning(Province.id)
    )


def add_record(db, province, month, *, synthetic=False):
    db.execute(
        insert(ClimateRecord).values(
            province_id=province,
            observation_month=date(2025, month, 1),
            data_source="Test fixture",
            is_synthetic=synthetic,
            available_at=datetime.now(UTC),
        )
    )


def test_dataset_guards(client, users):
    def requests():
        return [
            validate(client, HEADER),
            import_run(client, 1),
            client.get(f"{BASE}/datasets"),
            client.get(f"{BASE}/ingestion-runs"),
        ]

    assert {r.status_code for r in requests()} == {401}
    assert login(client).status_code == 200
    assert {r.status_code for r in requests()} == {403}


def test_file_errors(client, users, auth_settings, auth_db):
    assert login(client, "admin").status_code == 200
    auth_settings.csv_max_bytes = 128
    cases = [
        (b"x" * 129, 413, "PAYLOAD_TOO_LARGE"),
        (b"x" * 20_000, 413, "PAYLOAD_TOO_LARGE"),
        (b"\xff", 422, "VALIDATION_ERROR"),
        (b"province_code,observation_month\n", 422, "VALIDATION_ERROR"),
    ]
    for content, status, code in cases:
        response = validate(client, content)
        assert response.status_code == status
        assert response.json()["error"]["code"] == code
    assert not auth_db.execute(select(IngestionRun.id)).all()
    assert len(auth_db.execute(select(ActivityLog.id)).all()) == 5


def test_rows_and_partial_import(client, users, auth_db, province):
    assert login(client, "admin").status_code == 200
    add_record(auth_db, province, 1, synthetic=True)
    add_record(auth_db, province, 3)
    response = validate(
        client,
        "\ufeff"
        + HEADER
        + (
            "PH-LEY,2025-01,10,-2.1,Test fixture,0\n"
            "PH-LEY,2025-02,,,Test fixture,3\n"
            "PH-LEY,2025-01,10,0,Test fixture,0\n"
            "PH-LEY,2025-03,10,0,Test fixture,0\n"
            "unknown,2025-04,10,0,Test fixture,0\n"
            "PH-LEY,2025-13,10,0,Test fixture,0\n"
            "PH-LEY,2025-05,-1,NaN,,0\n"
            "PH-LEY,2025-06,bad,5.01,=formula,0\n"
            "PH-LEY,2025-07,0,0,\tformula,0\n"
            "PH-LEY,2025-08,0,0,+formula,0\n"
            "PH-LEY,2025-09,0,0,@formula,0\n"
        ),
    )
    assert response.status_code == 200
    result = response.json()["data"]
    assert (result["total"], result["accepted"], result["rejected"]) == (11, 2, 9)
    assert {(e["row"], e["column"]) for e in result["errors"]} == {
        (4, "observation_month"),
        (5, "observation_month"),
        (6, "province_code"),
        (7, "observation_month"),
        (8, "rainfall_mm"),
        (8, "spi3"),
        (8, "data_source"),
        (9, "rainfall_mm"),
        (9, "spi3"),
        (9, "data_source"),
        (10, "data_source"),
        (11, "data_source"),
        (12, "data_source"),
    }
    assert [r["drought_class"] for r in result["preview"]] == [
        classify_spi3(-2.1),
        None,
    ]
    run_id = result["ingestion_run_id"]
    assert len(auth_db.execute(select(ClimateRecord.id)).all()) == 2
    assert import_run(client, run_id).status_code == 409
    assert import_run(client, run_id, allow_partial=True).status_code == 200
    assert import_run(client, run_id, allow_partial=True).status_code == 409

    response = client.get(f"{BASE}/datasets", params={"page": 2, "page_size": 1}).json()
    assert response["meta"]["total"] == 3
    (record,) = response["data"]
    assert record["observation_month"] == "2025-02"
    assert record["ingestion_run_id"] == run_id
    assert record["is_synthetic"] is False
    assert record["available_at"]
    runs = client.get(f"{BASE}/ingestion-runs").json()
    assert runs["meta"]["total"] == 1
    assert runs["data"][0]["status"] == "imported"
    assert auth_db.scalars(
        select(ActivityLog.action).order_by(ActivityLog.id)
    ).all() == [
        "login_success",
        "datasets_validate",
        "datasets_import",
        "datasets_import",
        "datasets_import",
        "datasets_list",
        "ingestion_runs_list",
    ]


def test_import_rolls_back_if_data_changes_after_validation(
    client, users, auth_db, province
):
    assert login(client, "admin").status_code == 200
    result = validate(
        client,
        HEADER
        + (
            "PH-LEY,2025-01,10,-2,Test fixture,0\nPH-LEY,2025-02,10,-1,Test fixture,0\n"
        ),
    ).json()["data"]
    add_record(auth_db, province, 2)
    run_id = result["ingestion_run_id"]
    assert import_run(client, run_id).status_code == 409
    assert auth_db.scalars(select(ClimateRecord.observation_month)).all() == [
        date(2025, 2, 1)
    ]
    assert auth_db.scalar(select(IngestionRun.status)) == "failed"
    assert auth_db.scalars(select(ActivityLog.action).order_by(ActivityLog.id)).all()[
        -1
    ] == ("datasets_import")


def test_response_limits_preserve_full_staging(client, users, auth_db, province):
    assert login(client, "admin").status_code == 200
    good = "".join(
        f"PH-LEY,{year}-01,0,0,Test fixture,0\n" for year in range(2000, 2021)
    )
    bad = "unknown,2025-01,0,0,Test fixture,0\n" * 51
    result = validate(client, HEADER + good + bad).json()["data"]
    assert len(result["preview"]) == 20
    assert len(result["errors"]) == 50
    staging = auth_db.scalar(select(IngestionRun.errors))
    assert len(staging["accepted"]) == 21
    assert len(staging["rows"]) == 51
