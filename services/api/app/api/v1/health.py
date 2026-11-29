from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.core.responses import ResponseMeta, SuccessResponse
from app.db.connection import DatabaseStatus, database_status

router = APIRouter()


class HealthData(BaseModel):
    version: str
    database: DatabaseStatus


@router.get("/health")
def health(request: Request) -> SuccessResponse[HealthData]:
    return SuccessResponse(
        data=HealthData(
            version=request.app.version,
            database=database_status(request.app.state.engine),
        ),
        meta=ResponseMeta(is_synthetic=False, data_sources=[]),
    )
