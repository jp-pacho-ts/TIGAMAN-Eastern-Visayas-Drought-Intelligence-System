"""Persistence and API representation for stored predictions."""

from datetime import date, datetime

from pydantic import BaseModel, Field
from sqlalchemy import func, select
from tigaman_climate import class_label

from app.core.responses import ResponseMeta, SuccessResponse
from app.db.models import ClimateRecord, EnsoRecord, ModelVersion, Prediction, Province
from app.predictions import (
    ModelVersions,
    PredictionInputs,
    PredictionResult,
    ProviderName,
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
prediction_rows = (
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
