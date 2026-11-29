import json
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import CITEXT, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.core.config import REPO_ROOT

_class_contract = json.loads(
    (REPO_ROOT / "packages/contracts/drought-classes.json").read_text(encoding="utf-8")
)
_drought_class_ids = ", ".join(
    str(int(entry["id"])) for entry in _class_contract["classes"]
)



def spi3_class_sql(column: str) -> str:
    """SQL CASE mapping an SPI-3 column to its class id, built from the contract."""
    whens = []
    for entry in _class_contract["classes"]:
        bounds = []
        if entry["lower_exclusive"] is not None:
            bounds.append(f"{column} > {entry['lower_exclusive']}")
        if entry["upper_inclusive"] is not None:
            bounds.append(f"{column} <= {entry['upper_inclusive']}")
        whens.append(f"WHEN {' AND '.join(bounds)} THEN {int(entry['id'])}")
    return f"CASE {' '.join(whens)} END"


# Derived columns are stored (they record what was shown); these checks keep them consistent.
DERIVED_CHECKS = {
    "climate_records": {
        "ck_climate_spi3_class_match": "drought_class IS NULL OR drought_class = "
        + spi3_class_sql("spi3"),
    },
    "predictions": {
        "ck_predictions_spi3_class_match": "knn_derived_class = "
        + spi3_class_sql("knn_spi3"),
    },
    "enso_records": {
        "ck_enso_phase_matches_oni": "enso_phase = CASE WHEN oni >= 0.5 THEN 'el_nino' "
        "WHEN oni <= -0.5 THEN 'la_nina' ELSE 'neutral' END",
    },
    "ingestion_runs": {
        "ck_ingestion_counts": "accepted >= 0 AND rejected >= 0 AND total = accepted + rejected",
    },
}


def _derived(table: str) -> tuple[CheckConstraint, ...]:
    return tuple(CheckConstraint(sql, name=name) for name, sql in DERIVED_CHECKS[table].items())


class Base(DeclarativeBase):
    pass


class CreatedAt:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Observation(CreatedAt):
    observation_month: Mapped[date]
    data_source: Mapped[str] = mapped_column(Text)
    is_synthetic: Mapped[bool]
    available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Province(CreatedAt, Base):
    __tablename__ = "provinces"
    __table_args__ = (
        UniqueConstraint("name", name="uq_provinces_name"),
        UniqueConstraint("code", name="uq_provinces_code"),
    )

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    code: Mapped[str] = mapped_column(Text)


class ClimateRecord(Observation, Base):
    __tablename__ = "climate_records"
    __table_args__ = (
        CheckConstraint(
            "EXTRACT(DAY FROM observation_month) = 1", name="ck_climate_month_start"
        ),
        CheckConstraint("rainfall_mm >= 0", name="ck_climate_rainfall"),
        CheckConstraint("spi3 BETWEEN -5 AND 5", name="ck_climate_spi3"),
        CheckConstraint(
            f"drought_class IN ({_drought_class_ids})", name="ck_climate_drought_class"
        ),
        CheckConstraint(
            "(drought_class IS NULL) = (spi3 IS NULL)",
            name="ck_climate_spi3_class_nullity",
        ),
        UniqueConstraint(
            "province_id",
            "observation_month",
            "is_synthetic",
            name="uq_climate_province_month_synthetic",
        ),
        Index("ix_climate_records_observation_month", "observation_month"),
        *_derived("climate_records"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    province_id: Mapped[int] = mapped_column(ForeignKey("provinces.id"))
    rainfall_mm: Mapped[Decimal | None] = mapped_column(Numeric(7, 2))
    spi3: Mapped[Decimal | None] = mapped_column(Numeric(5, 3))
    drought_class: Mapped[int | None] = mapped_column(SmallInteger)
    ingestion_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("ingestion_runs.id")
    )


class EnsoRecord(Observation, Base):
    __tablename__ = "enso_records"
    __table_args__ = (
        CheckConstraint(
            "EXTRACT(DAY FROM observation_month) = 1", name="ck_enso_month_start"
        ),
        CheckConstraint(
            "enso_phase IN ('el_nino', 'la_nina', 'neutral')", name="ck_enso_phase"
        ),
        UniqueConstraint(
            "observation_month", "is_synthetic", name="uq_enso_month_synthetic"
        ),
        *_derived("enso_records"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    oni: Mapped[Decimal] = mapped_column(Numeric(4, 2))
    enso_phase: Mapped[str] = mapped_column(Text)


class ModelVersion(CreatedAt, Base):
    __tablename__ = "model_versions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('unavailable', 'registered', 'active', 'retired')",
            name="ck_model_version_status",
        ),
        UniqueConstraint("model_name", "version", name="uq_model_name_version"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    model_name: Mapped[str] = mapped_column(Text)
    algorithm: Mapped[str] = mapped_column(Text)
    version: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[dict[str, object]] = mapped_column(
        "metadata", JSONB, server_default=text("'{}'::jsonb")
    )


class Prediction(CreatedAt, Base):
    __tablename__ = "predictions"
    __table_args__ = (
        CheckConstraint(
            "models_agree = (decision_tree_class = knn_derived_class)",
            name="ck_predictions_models_agree",
        ),
        Index(
            "ix_predictions_province_forecast_month", "province_id", "forecast_month"
        ),
        *_derived("predictions"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    province_id: Mapped[int] = mapped_column(ForeignKey("provinces.id"))
    forecast_month: Mapped[date]
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    data_cutoff: Mapped[date]
    decision_tree_class: Mapped[int] = mapped_column(SmallInteger)
    knn_spi3: Mapped[Decimal] = mapped_column(Numeric(5, 3))
    knn_derived_class: Mapped[int] = mapped_column(SmallInteger)
    models_agree: Mapped[bool]
    provider: Mapped[str] = mapped_column(Text)
    is_synthetic: Mapped[bool]
    decision_tree_model_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("model_versions.id")
    )
    knn_model_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("model_versions.id")
    )
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    updated_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class User(CreatedAt, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('viewer', 'admin')", name="ck_users_role"),
        UniqueConstraint("email", name="uq_users_email"),
    )

    id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=func.gen_random_uuid()
    )
    email: Mapped[str] = mapped_column(CITEXT)
    password_hash: Mapped[str] = mapped_column(Text)
    display_name: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(Text, server_default="viewer")
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))


class ActivityLog(CreatedAt, Base):
    __tablename__ = "activity_logs"
    __table_args__ = (
        Index("ix_activity_logs_created_at_desc", text("created_at DESC")),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[dict[str, object]] = mapped_column(
        "metadata", JSONB, server_default=text("'{}'::jsonb")
    )


class IngestionRun(CreatedAt, Base):
    __tablename__ = "ingestion_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('validated', 'imported', 'failed')", name="ck_ingestion_status"
        ),
        *_derived("ingestion_runs"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    filename: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    total: Mapped[int]
    accepted: Mapped[int]
    rejected: Mapped[int]
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    # BE-08 stores row errors and staged rows under "rows" and "accepted".
    errors: Mapped[dict[str, list[dict[str, object]]] | list[dict[str, object]]] = (
        mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    )
