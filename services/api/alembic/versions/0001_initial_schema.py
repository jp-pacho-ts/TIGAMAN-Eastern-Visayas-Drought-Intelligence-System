"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-11-29 14:28:30.477301

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "enso_records",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("oni", sa.Numeric(precision=4, scale=2), nullable=False),
        sa.Column("enso_phase", sa.Text(), nullable=False),
        sa.Column("observation_month", sa.Date(), nullable=False),
        sa.Column("data_source", sa.Text(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "enso_phase IN ('el_nino', 'la_nina', 'neutral')", name="ck_enso_phase"
        ),
        sa.CheckConstraint(
            "EXTRACT(DAY FROM observation_month) = 1", name="ck_enso_month_start"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "observation_month", "is_synthetic", name="uq_enso_month_synthetic"
        ),
    )
    op.create_table(
        "model_versions",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("model_name", sa.Text(), nullable=False),
        sa.Column("algorithm", sa.Text(), nullable=False),
        sa.Column("version", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('unavailable', 'registered', 'active', 'retired')",
            name="ck_model_version_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("model_name", "version", name="uq_model_name_version"),
    )
    op.create_table(
        "provinces",
        sa.Column("id", sa.SmallInteger(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_provinces_code"),
        sa.UniqueConstraint("name", name="uq_provinces_name"),
    )
    op.create_table(
        "users",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("email", postgresql.CITEXT(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), server_default="viewer", nullable=False),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("role IN ('viewer', 'admin')", name="ck_users_role"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_table(
        "activity_logs",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_activity_logs_created_at_desc",
        "activity_logs",
        [sa.literal_column("created_at DESC")],
        unique=False,
    )
    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("filename", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("accepted", sa.Integer(), nullable=False),
        sa.Column("rejected", sa.Integer(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column(
            "errors",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('validated', 'imported', 'failed')", name="ck_ingestion_status"
        ),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "predictions",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("province_id", sa.SmallInteger(), nullable=False),
        sa.Column("forecast_month", sa.Date(), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data_cutoff", sa.Date(), nullable=False),
        sa.Column("decision_tree_class", sa.SmallInteger(), nullable=False),
        sa.Column("knn_spi3", sa.Numeric(precision=5, scale=3), nullable=False),
        sa.Column("knn_derived_class", sa.SmallInteger(), nullable=False),
        sa.Column("models_agree", sa.Boolean(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("decision_tree_model_version_id", sa.BigInteger(), nullable=True),
        sa.Column("knn_model_version_id", sa.BigInteger(), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_by", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "models_agree = (decision_tree_class = knn_derived_class)",
            name="ck_predictions_models_agree",
        ),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
        sa.ForeignKeyConstraint(
            ["decision_tree_model_version_id"], ["model_versions.id"]
        ),
        sa.ForeignKeyConstraint(["knn_model_version_id"], ["model_versions.id"]),
        sa.ForeignKeyConstraint(["province_id"], ["provinces.id"]),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_predictions_province_forecast_month",
        "predictions",
        ["province_id", "forecast_month"],
        unique=False,
    )
    op.create_table(
        "climate_records",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("province_id", sa.SmallInteger(), nullable=False),
        sa.Column("rainfall_mm", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.Column("spi3", sa.Numeric(precision=5, scale=3), nullable=True),
        sa.Column("drought_class", sa.SmallInteger(), nullable=True),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.Column("observation_month", sa.Date(), nullable=False),
        sa.Column("data_source", sa.Text(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "(drought_class IS NULL) = (spi3 IS NULL)",
            name="ck_climate_spi3_class_nullity",
        ),
        sa.CheckConstraint(
            "EXTRACT(DAY FROM observation_month) = 1", name="ck_climate_month_start"
        ),
        sa.CheckConstraint(
            "drought_class IN (0, 1, 2, 3)", name="ck_climate_drought_class"
        ),
        sa.CheckConstraint("rainfall_mm >= 0", name="ck_climate_rainfall"),
        sa.CheckConstraint("spi3 BETWEEN -5 AND 5", name="ck_climate_spi3"),
        sa.ForeignKeyConstraint(["ingestion_run_id"], ["ingestion_runs.id"]),
        sa.ForeignKeyConstraint(["province_id"], ["provinces.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "province_id",
            "observation_month",
            "is_synthetic",
            name="uq_climate_province_month_synthetic",
        ),
    )
    op.create_index(
        "ix_climate_records_observation_month",
        "climate_records",
        ["observation_month"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_climate_records_observation_month", table_name="climate_records")
    op.drop_table("climate_records")
    op.drop_index("ix_predictions_province_forecast_month", table_name="predictions")
    op.drop_table("predictions")
    op.drop_table("ingestion_runs")
    op.drop_index("ix_activity_logs_created_at_desc", table_name="activity_logs")
    op.drop_table("activity_logs")
    op.drop_table("users")
    op.drop_table("provinces")
    op.drop_table("model_versions")
    op.drop_table("enso_records")
