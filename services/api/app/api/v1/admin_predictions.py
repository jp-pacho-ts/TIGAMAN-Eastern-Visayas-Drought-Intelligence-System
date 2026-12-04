from dataclasses import replace
from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy import insert

from app.api.v1.public import ErrorResponse, Month, filter_errors, find_province
from app.core.auth import auth_session, require_admin
from app.core.errors import APIError
from app.core.responses import ResponseMeta, SuccessResponse
from app.db.models import ActivityLog, Prediction, User
from app.predictions import MissingObservation, ProviderUnavailable, select_provider
from app.predictions.records import (
    PredictionData,
    PredictionPage,
    load_features,
    load_inputs,
    prediction_data,
    prediction_page,
    prediction_rows,
    prediction_values,
    version_ids,
)

router = APIRouter(
    prefix="/predictions",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
Admin = Annotated[User, Depends(require_admin)]


class GeneratePredictionRequest(BaseModel):
    province: str
    observation_month: Month


@router.post("/generate", responses=filter_errors)
def generate_prediction(
    body: GeneratePredictionRequest, request: Request, user: Admin
) -> SuccessResponse[PredictionData]:
    month = date.fromisoformat(f"{body.observation_month}-01")
    if month == date(9999, 12, 1):
        raise APIError(422, "VALIDATION_ERROR", "Forecast month is out of range")
    with auth_session(request) as session, session.begin():
        province_id = find_province(session, body.province)
        inputs = load_inputs(session, province_id, month)
        if inputs is None:
            raise APIError(
                422, "VALIDATION_ERROR", "Observed SPI-3 is unavailable for this month"
            )
        provider = select_provider(
            request.app.state.settings,
            lambda *_: inputs,
            lambda code, m: load_features(session, province_id, code, m),
        )
        try:
            result = provider.predict(body.province, month)
        except ProviderUnavailable as exc:
            raise APIError(503, "PROVIDER_UNAVAILABLE", str(exc)) from exc
        except MissingObservation as exc:
            raise APIError(422, "VALIDATION_ERROR", str(exc)) from exc

        if result.provider == "mock":
            result = replace(result, issued_at=datetime.now(UTC))
        prediction_id = session.scalar(
            insert(Prediction)
            .values(
                **prediction_values(result),
                **version_ids(session, result),
                province_id=province_id,
                created_by=user.id,
            )
            .returning(Prediction.id)
        )
        session.add(
            ActivityLog(
                user_id=user.id,
                action="predictions_generate",
                metadata_json={
                    "prediction_id": prediction_id,
                    "province": body.province,
                    "observation_month": body.observation_month,
                    "provider": result.provider,
                },
            )
        )
        data = prediction_data(
            session.execute(prediction_rows.where(Prediction.id == prediction_id)).one()
        )
    return SuccessResponse(
        data=data,
        meta=ResponseMeta(
            is_synthetic=data.is_synthetic, data_sources=[data.data_source]
        ),
    )


@router.get(
    "", responses={422: {"model": ErrorResponse}, 503: {"model": ErrorResponse}}
)
def list_predictions(
    request: Request,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=500)] = 50,
) -> PredictionPage:
    with auth_session(request) as session:
        return prediction_page(session, prediction_rows, page, page_size)
