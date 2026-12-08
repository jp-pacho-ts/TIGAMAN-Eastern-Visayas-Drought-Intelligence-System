import hashlib
import json
from collections import Counter
from collections.abc import Iterator, Sequence
from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import Connection, func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session
from tigaman_climate import class_label

from app.core.errors import APIError
from app.core.report_csv import report_csv
from app.core.responses import ResponseMeta, SuccessResponse
from app.db.models import ClimateRecord, EnsoRecord, ModelVersion, Prediction, Province
from app.predictions import (
    ProviderStatus,
    SklearnPredictionProvider,
    month_plus,
    next_month,
    select_provider,
)
from app.predictions.outlook import WARNING_CUTOFF, province_outlooks
from app.predictions.records import (
    PredictionData,
    PredictionPage,
    h2_prediction_rows,
    newest_first,
    prediction_data,
    prediction_page,
    prediction_rows,
)

MONTH_PATTERN = (
    r"^([1-9][0-9]{3}|0[1-9][0-9]{2}|00[1-9][0-9]|000[1-9])-(0[1-9]|1[0-2])$"
)
Month = Annotated[str, Field(pattern=MONTH_PATTERN)]


class ErrorDetail(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class ErrorData(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] | None = None


class ErrorResponse(BaseModel):
    error: ErrorData


router = APIRouter(
    tags=["public"],
    responses={500: {"model": ErrorResponse}},
)
database_error = {503: {"model": ErrorResponse}}
filter_errors = {
    404: {"model": ErrorResponse},
    422: {"model": ErrorResponse},
    **database_error,
}


class ProvinceData(BaseModel):
    code: str
    name: str


class ObservationData(BaseModel):
    is_synthetic: bool
    data_source: str


class ClimateData(ObservationData):
    province: str
    observation_month: Month
    rainfall_mm: float | None
    spi3: float | None
    drought_class: int | None
    drought_label: str
    available_at: datetime


class EnsoData(ObservationData):
    month: Month
    oni: float
    enso_phase: Literal["el_nino", "la_nina", "neutral"]


class ClimateMeta(ResponseMeta):
    total: int


class ClimateResponse(SuccessResponse[list[ClimateData]]):
    meta: ClimateMeta


class CategoryCounts(BaseModel):
    class_0: int = Field(alias="0")
    class_1: int = Field(alias="1")
    class_2: int = Field(alias="2")
    class_3: int = Field(alias="3")
    missing: int


class DashboardData(BaseModel):
    month: Month | None
    latest_available_month: Month | None
    available_months: list[Month]
    climate: list[ClimateData]
    enso: EnsoData | None
    regional_summary: CategoryCounts
    prediction: PredictionData | None
    predictions: list[PredictionData] = Field(
        description="Newest prediction per province for the month after the selected observation month."
    )
    predictions_2_months: list[PredictionData] = Field(
        default=[],
        description="Two-months-ahead models, one per province, for two months after the selected observation "
        "month. Less reliable than `predictions`; empty when no 2-month bundle is configured.",
    )


class ModelVersionData(BaseModel):
    id: int
    model_name: str
    algorithm: str
    version: str
    status: Literal["unavailable", "registered", "active", "retired"]
    metadata: dict[str, object]
    created_at: datetime


class ModelStatusData(ProviderStatus):
    provider_is_synthetic: bool
    model_versions: list[ModelVersionData]


class ClassMetric(BaseModel):
    label: str
    precision: float
    recall: float
    f1: float
    support: int


class ClassificationEvaluation(BaseModel):
    accuracy: float
    macro_f1: float
    weighted_f1: float
    drought_recall: float | None
    per_class: list[ClassMetric]
    confusion_labels: list[str]
    confusion_matrix: list[list[int]]


class RegressionEvaluation(BaseModel):
    rmse: float
    mae: float
    r2: float


class KnnEvaluation(BaseModel):
    regression: RegressionEvaluation
    derived_class: ClassificationEvaluation


class BaselineEvaluation(BaseModel):
    name: Literal["persistence", "climatology"]
    macro_f1: float
    drought_recall: float | None
    rmse: float


class EvaluationData(BaseModel):
    """Test-period results copied from the reviewed bundle's model_evaluation.json; never computed here."""

    status: Literal["unavailable", "available"]
    decision_tree: ClassificationEvaluation | None
    knn: KnnEvaluation | None
    test_period: list[str] | None = None
    n_test: int | None = None
    models_agree_rate: float | None = None
    baselines: list[BaselineEvaluation] = []


def classification_evaluation(c: dict) -> ClassificationEvaluation:
    return ClassificationEvaluation(
        accuracy=c["accuracy"],
        macro_f1=c["macro_f1"],
        weighted_f1=c["weighted_f1"],
        drought_recall=c["drought_recall"],
        per_class=[ClassMetric(label=k, **v) for k, v in c["per_class"].items()],
        confusion_labels=c["confusion_matrix"]["labels"],
        confusion_matrix=c["confusion_matrix"]["matrix"],
    )


def evaluation_from_bundle(bundle_dir) -> EvaluationData:
    raw = (bundle_dir / "model_evaluation.json").read_bytes()
    sums = json.loads(
        (bundle_dir / "artifact_checksums.json").read_text(encoding="utf-8")
    )["files"]
    if hashlib.sha256(raw).hexdigest() != sums.get("model_evaluation.json"):
        raise APIError(
            503,
            "PROVIDER_UNAVAILABLE",
            "model_evaluation.json does not match its checksum",
        )
    ev = json.loads(raw)
    main = ev["with_enso"]
    return EvaluationData(
        status="available",
        decision_tree=classification_evaluation(main["decision_tree"]),
        knn=KnnEvaluation(
            regression=RegressionEvaluation(
                **{k: main["knn_regression"][k] for k in ("rmse", "mae", "r2")}
            ),
            derived_class=classification_evaluation(main["knn_derived_class"]),
        ),
        test_period=ev["test_period"],
        n_test=ev["n_test"],
        models_agree_rate=main["models_agree_rate"],
        baselines=[
            BaselineEvaluation(
                name=name,
                macro_f1=b["classification"]["macro_f1"],
                drought_recall=b["classification"]["drought_recall"],
                rmse=b["regression"]["rmse"],
            )
            for name, b in ev["baselines"].items()
        ],
    )


def get_connection(request: Request) -> Iterator[Connection]:
    engine = request.app.state.engine
    if engine is None:
        raise APIError(503, "SERVICE_UNAVAILABLE", "Database is unavailable")
    with engine.connect() as connection:
        yield connection


Database = Annotated[Connection, Depends(get_connection)]


def month_bounds(
    start: Annotated[str, Query(alias="from", pattern=MONTH_PATTERN)],
    end: Annotated[str, Query(alias="to", pattern=MONTH_PATTERN)],
) -> tuple[date, date]:
    if start > end:
        raise APIError(422, "VALIDATION_ERROR", "'from' must be on or before 'to'")
    return date.fromisoformat(f"{start}-01"), date.fromisoformat(f"{end}-01")


MonthBounds = Annotated[tuple[date, date], Depends(month_bounds)]


def find_province(connection: Connection | Session, code: str | None) -> int | None:
    if code is None:
        return None
    province_id = connection.scalar(select(Province.id).where(Province.code == code))
    if province_id is None:
        raise APIError(404, "NOT_FOUND", "Province not found")
    return province_id


def provenance(rows: Sequence[ObservationData | PredictionData] = ()) -> dict:
    return {
        "is_synthetic": any(row.is_synthetic for row in rows),
        "data_sources": sorted({row.data_source for row in rows}),
    }


def format_month(month: date) -> str:
    return month.isoformat()[:7]


climate_rows = select(
    Province.code.label("province"),
    ClimateRecord.observation_month,
    ClimateRecord.rainfall_mm,
    ClimateRecord.spi3,
    ClimateRecord.drought_class,
    ClimateRecord.available_at,
    ClimateRecord.is_synthetic,
    ClimateRecord.data_source,
).join(Province, Province.id == ClimateRecord.province_id)

enso_rows = select(
    EnsoRecord.observation_month,
    EnsoRecord.oni,
    EnsoRecord.enso_phase,
    EnsoRecord.is_synthetic,
    EnsoRecord.data_source,
)


def climate_data(rows) -> list[ClimateData]:
    return [
        ClimateData.model_validate(
            dict(
                row,
                observation_month=format_month(row.observation_month),
                drought_label=class_label(row.drought_class),
            )
        )
        for row in rows
    ]


def filtered_climate(bounds: tuple[date, date], province_id: int | None):
    query = climate_rows.where(ClimateRecord.observation_month.between(*bounds))
    if province_id is not None:
        query = query.where(ClimateRecord.province_id == province_id)
    return query


climate_order = (
    ClimateRecord.observation_month,
    Province.code,
    ClimateRecord.is_synthetic,
)


def filtered_predictions(bounds: tuple[date, date], province_id: int | None):
    query = prediction_rows.where(Prediction.forecast_month.between(*bounds))
    if province_id is not None:
        query = query.where(Prediction.province_id == province_id)
    return query


def enso_data(row) -> EnsoData:
    return EnsoData.model_validate(dict(row, month=format_month(row.observation_month)))


@router.get("/provinces", responses=database_error)
def provinces(connection: Database) -> SuccessResponse[list[ProvinceData]]:
    rows = connection.execute(
        select(Province.code, Province.name).order_by(Province.code)
    )
    return SuccessResponse(
        data=[ProvinceData(code=code, name=name) for code, name in rows],
        meta=ResponseMeta(**provenance()),
    )


@router.get("/climate", responses=filter_errors)
def climate(
    bounds: MonthBounds,
    connection: Database,
    province: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[
        int, Query(ge=1, le=1000, description="Climate records per page, up to 1000.")
    ] = 50,
) -> ClimateResponse:
    province_id = find_province(connection, province)
    query = filtered_climate(bounds, province_id)

    total = connection.scalar(select(func.count()).select_from(query.subquery()))
    offset = (page - 1) * page_size
    records = []
    if offset < total:
        rows = connection.execute(
            query.order_by(*climate_order).offset(offset).limit(page_size)
        ).mappings()
        records = climate_data(rows)

    return ClimateResponse(
        data=records, meta=ClimateMeta(total=total, **provenance(records))
    )


@router.get("/enso", responses={422: {"model": ErrorResponse}, **database_error})
def enso(bounds: MonthBounds, connection: Database) -> SuccessResponse[list[EnsoData]]:
    rows = connection.execute(
        enso_rows.where(EnsoRecord.observation_month.between(*bounds)).order_by(
            EnsoRecord.observation_month, EnsoRecord.is_synthetic
        )
    ).mappings()
    records = [enso_data(row) for row in rows]
    return SuccessResponse(data=records, meta=ResponseMeta(**provenance(records)))


@router.get("/dashboard", responses=filter_errors)
def dashboard(
    connection: Database,
    province: str | None = None,
    month: Annotated[str | None, Query(pattern=MONTH_PATTERN)] = None,
) -> SuccessResponse[DashboardData]:
    find_province(connection, province)
    available_months = [
        format_month(value)
        for value in connection.scalars(
            select(ClimateRecord.observation_month)
            .distinct()
            .order_by(ClimateRecord.observation_month.desc())
        )
    ]
    latest = next(iter(available_months), None)
    selected_month = month or latest
    regional_records = []
    enso_record = None
    predictions = []
    predictions_2 = []
    if selected_month is not None:
        month_start = date.fromisoformat(f"{selected_month}-01")
        # Real rows sort first. Keep one row per province for regional counts.
        rows = connection.execute(
            climate_rows.where(ClimateRecord.observation_month == month_start).order_by(
                Province.code, ClimateRecord.is_synthetic
            )
        ).mappings()
        by_province = {}
        for row in rows:
            by_province.setdefault(row.province, row)
        regional_records = climate_data(by_province.values())
        row = (
            connection.execute(
                enso_rows.where(EnsoRecord.observation_month == month_start)
                .order_by(EnsoRecord.is_synthetic)
                .limit(1)
            )
            .mappings()
            .first()
        )
        if row is not None:
            enso_record = enso_data(row)

        if month_start != date(9999, 12, 1):
            query = (
                prediction_rows.where(
                    Prediction.forecast_month == next_month(month_start)
                )
                .ext(distinct_on(Province.code))
                .order_by(Province.code, *newest_first)
            )
            predictions = [prediction_data(row) for row in connection.execute(query)]
            query = (
                h2_prediction_rows.where(
                    Prediction.forecast_month == month_plus(month_start, 2)
                )
                .ext(distinct_on(Province.code))
                .order_by(Province.code, *newest_first)
            )
            predictions_2 = [prediction_data(row) for row in connection.execute(query)]

    counts = Counter(record.drought_class for record in regional_records)
    province_count = connection.scalar(select(func.count()).select_from(Province))
    counts[None] += province_count - len(regional_records)
    summary = CategoryCounts.model_validate(
        {str(category): counts[category] for category in range(4)}
        | {"missing": counts[None]}
    )
    # The regional summary uses every regional row, even with a province filter.
    contributing_rows = [*regional_records, *predictions, *predictions_2]
    if enso_record is not None:
        contributing_rows.append(enso_record)
    return SuccessResponse(
        data=DashboardData(
            month=selected_month,
            latest_available_month=latest,
            available_months=available_months,
            climate=[
                row
                for row in regional_records
                if province is None or row.province == province
            ],
            enso=enso_record,
            regional_summary=summary,
            prediction=next(
                (row for row in predictions if row.province == province), None
            ),
            predictions=predictions,
            predictions_2_months=predictions_2,
        ),
        meta=ResponseMeta(**provenance(contributing_rows)),
    )


@router.get("/models/status", responses=database_error)
def model_status(
    request: Request, connection: Database
) -> SuccessResponse[ModelStatusData]:
    table = ModelVersion.__table__
    rows = connection.execute(
        select(table).order_by(ModelVersion.model_name, ModelVersion.version)
    ).mappings()
    provider = select_provider(request.app.state.settings, lambda *_: None)
    status = provider.status()
    is_synthetic = status.provider == "mock"
    return SuccessResponse(
        data=ModelStatusData(
            **status.model_dump(),
            provider_is_synthetic=is_synthetic,
            model_versions=[ModelVersionData.model_validate(row) for row in rows],
        ),
        meta=ResponseMeta(is_synthetic=is_synthetic, data_sources=[]),
    )


@router.get("/models/evaluation")
def model_evaluation(request: Request) -> SuccessResponse[EvaluationData]:
    provider = select_provider(request.app.state.settings, lambda *_: None)
    if (
        isinstance(provider, SklearnPredictionProvider)
        and provider.status().status == "available"
    ):
        data = evaluation_from_bundle(provider.dir)
        return SuccessResponse(
            data=data, meta=ResponseMeta(is_synthetic=False, data_sources=["sklearn"])
        )
    return SuccessResponse(
        data=EvaluationData(status="unavailable", decision_tree=None, knn=None),
        meta=ResponseMeta(**provenance()),
    )


class OutlookItem(BaseModel):
    province: str
    observation_month: str
    forecast_month: str
    drought_probability: float
    class_probabilities: list[float] = Field(
        description="Classes 0-3, in contract order"
    )
    spi3_p10: float
    spi3_median: float
    spi3_p90: float
    warning: bool = Field(description="drought_probability >= warning_cutoff")


class OutlookData(BaseModel):
    status: Literal["available", "unavailable"]
    reason: str | None = None
    warning_cutoff: float
    method: str
    items: list[OutlookItem]


OUTLOOK_METHOD = (
    "Probability that next month's SPI-3 falls in each class, given the rainfall already observed "
    "and the 1981-2010 rainfall climatology of the target month. No rainfall forecast is used."
)


@router.get("/predictions/outlook", responses=filter_errors)
def drought_outlook(
    request: Request,
    connection: Database,
    province: str | None = None,
    month: Annotated[str | None, Query(pattern=MONTH_PATTERN)] = None,
) -> SuccessResponse[OutlookData]:
    """Drought probability for the month after `month` (default: the latest observed month)."""
    find_province(connection, province)
    provider = select_provider(request.app.state.settings, lambda *_: None)
    status = provider.status()
    if (
        not isinstance(provider, SklearnPredictionProvider)
        or status.status != "available"
    ):
        return SuccessResponse(
            data=OutlookData(
                status="unavailable",
                reason=status.reason
                or "needs real observations and the trained bundle",
                warning_cutoff=WARNING_CUTOFF,
                method=OUTLOOK_METHOD,
                items=[],
            ),
            meta=ResponseMeta(**provenance()),
        )
    observed = date.fromisoformat(f"{month}-01") if month else None
    items = [
        OutlookItem(
            province=r["province"],
            observation_month=format_month(r["observation_month"]),
            forecast_month=format_month(r["forecast_month"]),
            drought_probability=round(r["outlook"].drought_probability, 4),
            class_probabilities=[round(p, 4) for p in r["outlook"].class_probabilities],
            spi3_p10=round(r["outlook"].spi3_quantiles[0], 3),
            spi3_median=round(r["outlook"].spi3_quantiles[1], 3),
            spi3_p90=round(r["outlook"].spi3_quantiles[2], 3),
            warning=r["outlook"].drought_probability >= WARNING_CUTOFF,
        )
        for r in province_outlooks(connection, provider.dir, observed)
        if province is None or r["province"] == province
    ]
    return SuccessResponse(
        data=OutlookData(
            status="available",
            warning_cutoff=WARNING_CUTOFF,
            method=OUTLOOK_METHOD,
            items=items,
        ),
        meta=ResponseMeta(is_synthetic=False, data_sources=["CHIRPS v3.0"]),
    )


@router.get("/predictions/latest", responses=filter_errors)
def latest_predictions(
    connection: Database, province: str | None = None
) -> SuccessResponse[list[PredictionData]]:
    province_id = find_province(connection, province)
    query = prediction_rows.ext(distinct_on(Province.code)).order_by(
        Province.code, Prediction.forecast_month.desc(), *newest_first
    )
    if province_id is not None:
        query = query.where(Prediction.province_id == province_id)
    records = [prediction_data(row) for row in connection.execute(query)]
    return SuccessResponse(data=records, meta=ResponseMeta(**provenance(records)))


@router.get("/predictions/history", responses=filter_errors)
def prediction_history(
    bounds: MonthBounds,
    connection: Database,
    province: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=500)] = 50,
) -> PredictionPage:
    province_id = find_province(connection, province)
    query = filtered_predictions(bounds, province_id)
    return prediction_page(connection, query, page, page_size)


prediction_columns = (
    "province",
    "forecast_month",
    "issued_at",
    "data_cutoff",
    "decision_tree.class",
    "decision_tree.label",
    "knn.spi3",
    "knn.derived_class",
    "knn.label",
    "models_agree",
    "provider",
    "model_versions.dt",
    "model_versions.knn",
    "is_synthetic",
)


def prediction_csv_row(record: PredictionData) -> Iterator[object]:
    data = record.model_dump(mode="json", by_alias=True)
    for column in prediction_columns:
        parent, _, child = column.partition(".")
        value = data[parent]
        yield (value or {}).get(child) if child else value


def summary_csv_rows(records: Sequence[ClimateData]) -> Iterator[tuple]:
    by_month: dict[str, Counter[int | None]] = {}
    for record in records:
        counts = by_month.setdefault(record.observation_month, Counter())
        counts[record.drought_class] += 1
    for month, counts in by_month.items():
        yield month, counts[0], counts[1], counts[2], counts[3], counts[None]


@router.get(
    "/reports/export",
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "CSV report with provenance comments",
            "content": {"text/csv": {"schema": {"type": "string"}}},
            "headers": {"Content-Disposition": {"schema": {"type": "string"}}},
        },
        **filter_errors,
    },
)
def export_report(
    bounds: MonthBounds,
    connection: Database,
    report_type: Annotated[
        Literal["climate", "predictions", "summary"], Query(alias="type")
    ],
    province: str | None = None,
    file_format: Annotated[Literal["csv"], Query(alias="format")] = "csv",
) -> StreamingResponse:
    province_id = find_province(connection, province)
    start, end = map(format_month, bounds)
    filters = {
        "type": report_type,
        "province": province,
        "from": start,
        "to": end,
        "format": file_format,
    }
    if report_type == "predictions":
        query = filtered_predictions(bounds, province_id).order_by(
            Prediction.forecast_month.desc(), *newest_first
        )
        predictions = [prediction_data(row) for row in connection.execute(query)]
        meta = ResponseMeta(**provenance(predictions))
        columns = prediction_columns
        rows = (prediction_csv_row(record) for record in predictions)
    else:
        query = filtered_climate(bounds, province_id).order_by(*climate_order)
        observations = climate_data(connection.execute(query).mappings())
        meta = ResponseMeta(**provenance(observations))
        if report_type == "summary":
            columns = ("month", "0", "1", "2", "3", "missing")
            rows = summary_csv_rows(observations)
        else:
            columns = tuple(ClimateData.model_fields)
            rows = (record.model_dump(mode="json").values() for record in observations)

    return StreamingResponse(
        report_csv(meta, filters, columns, rows),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="tigaman-{report_type}-{start}-{end}.csv"'
        },
    )
