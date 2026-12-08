"""Persistence and API representation for stored predictions."""

import math
from datetime import UTC, date, datetime

from pydantic import BaseModel, Field
from sqlalchemy import func, select
from tigaman_climate import class_label

from app.core.responses import ResponseMeta, SuccessResponse
from app.db.models import ClimateRecord, EnsoRecord, ModelVersion, Prediction, Province
from app.predictions import (
    H2_PROVIDER,
    ModelVersions,
    PredictionInputs,
    PredictionResult,
    ProviderName,
    month_plus,
    next_month,
)


class DecisionTreeData(BaseModel):
    drought_class: int = Field(serialization_alias="class")
    label: str


class KnnData(BaseModel):
    spi3: float
    derived_class: int
    label: str


class PredictionData(BaseModel):
    province: str
    forecast_month: str
    issued_at: datetime
    data_cutoff: date
    decision_tree: DecisionTreeData
    knn: KnnData
    models_agree: bool
    provider: ProviderName
    model_versions: ModelVersions | None
    is_synthetic: bool

    @property
    def data_source(self) -> str:
        return self.provider


class PredictionMeta(ResponseMeta):
    total: int


class PredictionPage(SuccessResponse[list[PredictionData]]):
    meta: PredictionMeta


prediction_table = Prediction.__table__
dt_version = ModelVersion.__table__.alias("dt_version")
knn_version = ModelVersion.__table__.alias("knn_version")
all_prediction_rows = (
    select(
        prediction_table,
        Province.code.label("province"),
        dt_version.c.version.label("dt_version"),
        knn_version.c.version.label("knn_version"),
    )
    .join(Province, Province.id == Prediction.province_id)
    .outerjoin(dt_version, dt_version.c.id == Prediction.decision_tree_model_version_id)
    .outerjoin(knn_version, knn_version.c.id == Prediction.knn_model_version_id)
)
# Every existing view is about 1-month forecasts; 2-month rows are read only where asked for.
prediction_rows = all_prediction_rows.where(Prediction.provider != H2_PROVIDER)
h2_prediction_rows = all_prediction_rows.where(Prediction.provider == H2_PROVIDER)
newest_first = (Prediction.issued_at.desc(), Prediction.id.desc())


def prediction_values(result: PredictionResult) -> dict:
    return {
        "forecast_month": result.forecast_month,
        "issued_at": result.issued_at,
        "data_cutoff": result.data_cutoff,
        "decision_tree_class": result.decision_tree_class,
        "knn_spi3": result.knn_predicted_spi3,
        "knn_derived_class": result.knn_derived_class,
        "models_agree": result.models_agree,
        "provider": result.provider,
        "is_synthetic": result.is_synthetic,
    }


def prediction_data(row) -> PredictionData:
    versions = None
    if row.dt_version is not None or row.knn_version is not None:
        versions = ModelVersions(dt=row.dt_version, knn=row.knn_version)
    return PredictionData(
        province=row.province,
        forecast_month=row.forecast_month.isoformat()[:7],
        issued_at=row.issued_at,
        data_cutoff=row.data_cutoff,
        decision_tree=DecisionTreeData(
            drought_class=row.decision_tree_class,
            label=class_label(row.decision_tree_class),
        ),
        knn=KnnData(
            spi3=row.knn_spi3,
            derived_class=row.knn_derived_class,
            label=class_label(row.knn_derived_class),
        ),
        models_agree=row.models_agree,
        provider=row.provider,
        model_versions=versions,
        is_synthetic=row.is_synthetic,
    )


def prediction_page(db, query, page: int, page_size: int) -> PredictionPage:
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    offset = (page - 1) * page_size
    records = []
    if offset < total:
        rows = db.execute(
            query.order_by(Prediction.forecast_month.desc(), *newest_first)
            .offset(offset)
            .limit(page_size)
        )
        records = [prediction_data(row) for row in rows]
    return PredictionPage(
        data=records,
        meta=PredictionMeta(
            total=total,
            is_synthetic=any(row.is_synthetic for row in records),
            data_sources=sorted({row.data_source for row in records}),
        ),
    )


def previous_month(month: date) -> date:
    return date(month.year - (month.month == 1), (month.month - 2) % 12 + 1, 1)


def load_features(
    db, province_id: int, code: str, month: date, horizon: int = 1
) -> dict | None:
    """Model features for data month `month`, from real (non-synthetic) records only.

    Same rules as ml/src/features/build.py: rainfall of t, t-1, t-2 and their sum; SPI-3 of t and
    t-1; the latest ONI published by the first day of t+1 and the month before it; sin/cos of the
    target month. Returns None if any input is missing; nothing is filled in.
    """
    m1 = previous_month(month)
    m2 = previous_month(m1)
    rows = {
        r.observation_month: r
        for r in db.execute(
            select(
                ClimateRecord.observation_month,
                ClimateRecord.rainfall_mm,
                ClimateRecord.spi3,
            ).where(
                ClimateRecord.province_id == province_id,
                ClimateRecord.observation_month.in_([month, m1, m2]),
                ClimateRecord.is_synthetic.is_(False),
            )
        )
    }
    if len(rows) < 3 or any(r.rainfall_mm is None for r in rows.values()):
        return None
    if rows[month].spi3 is None or rows[m1].spi3 is None:
        return None
    # Issued on the 1st of the month after the data month whatever the horizon; sin/cos describe the target.
    target = month_plus(month, horizon)
    issued = next_month(month)
    issue = datetime(issued.year, issued.month, 1, tzinfo=UTC)
    oni = db.execute(
        select(EnsoRecord.observation_month, EnsoRecord.oni)
        .where(EnsoRecord.is_synthetic.is_(False), EnsoRecord.available_at <= issue)
        .order_by(EnsoRecord.observation_month.desc())
        .limit(2)
    ).all()
    if (
        len(oni) < 2
        or previous_month(oni[0].observation_month) != oni[1].observation_month
    ):
        return None
    rain = [float(rows[m].rainfall_mm) for m in (month, m1, m2)]
    return {
        "province_id": code,
        "rainfall": rain[0],
        "rainfall_lag1": rain[1],
        "rainfall_lag2": rain[2],
        "rainfall_3month": sum(rain),
        "oni": float(oni[0].oni),
        "oni_lag1": float(oni[1].oni),
        "spi3": float(rows[month].spi3),
        "spi3_lag1": float(rows[m1].spi3),
        "month_sin": math.sin(2 * math.pi * target.month / 12),
        "month_cos": math.cos(2 * math.pi * target.month / 12),
    }


def version_ids(db, result: PredictionResult) -> dict:
    """Foreign keys to the registered model_versions rows named in the result."""
    if result.model_versions is None:
        return {}
    ids = {}
    for key, name, version in (
        (
            "decision_tree_model_version_id",
            "decision_tree_classifier",
            result.model_versions.dt,
        ),
        ("knn_model_version_id", "knn_regressor", result.model_versions.knn),
    ):
        ids[key] = db.scalar(
            select(ModelVersion.id).where(
                ModelVersion.model_name == name, ModelVersion.version == version
            )
        )
    return ids


def load_inputs(db, province_id: int, month: date) -> PredictionInputs | None:
    observation = db.execute(
        select(
            ClimateRecord.spi3, ClimateRecord.available_at, ClimateRecord.is_synthetic
        )
        .where(
            ClimateRecord.province_id == province_id,
            ClimateRecord.observation_month == month,
        )
        .order_by(ClimateRecord.is_synthetic)
        .limit(1)
    ).first()
    if observation is None or observation.spi3 is None:
        return None

    oni = db.scalar(
        select(EnsoRecord.oni).where(
            EnsoRecord.observation_month == month,
            EnsoRecord.available_at <= observation.available_at,
            EnsoRecord.is_synthetic == observation.is_synthetic,
        )
    )
    return PredictionInputs(observation.spi3, oni, observation.available_at)
