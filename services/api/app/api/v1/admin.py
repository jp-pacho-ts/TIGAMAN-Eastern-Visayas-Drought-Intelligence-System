from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, field_validator
from sqlalchemy import func, select

from app.api.v1.admin_datasets import ListMeta, ListResponse, Page, PageSize
from app.api.v1.admin_datasets import router as datasets_router
from app.api.v1.admin_predictions import router as predictions_router
from app.core.auth import auth_session, require_admin
from app.core.responses import ResponseMeta, SuccessResponse
from app.db.models import ActivityLog, User

router = APIRouter(
    prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)]
)


def redact_password_fields(value: object) -> object:
    if isinstance(value, dict):
        return {
            key: redact_password_fields(item)
            for key, item in value.items()
            if "password" not in key.casefold()
        }
    if isinstance(value, list):
        return [redact_password_fields(item) for item in value]
    return value


class ActivityEntry(BaseModel):
    id: int
    created_at: datetime
    action: str
    user_email: str | None
    metadata: dict[str, object]

    @field_validator("metadata", mode="before")
    @classmethod
    def redact_metadata(cls, value: object) -> object:
        return redact_password_fields(value)


@router.get("/activity")
def list_activity(
    request: Request,
    response: Response,
    page: Page = 1,
    page_size: PageSize = 50,
    action: Annotated[str | None, Query(description="Exact activity action")] = None,
) -> ListResponse[ActivityEntry]:
    query = select(
        ActivityLog.id,
        ActivityLog.created_at,
        ActivityLog.action,
        User.email.label("user_email"),
        ActivityLog.metadata_json.label("metadata"),
    ).outerjoin(User, User.id == ActivityLog.user_id)
    if action is not None:
        query = query.where(ActivityLog.action == action)

    offset = (page - 1) * page_size
    with auth_session(request) as session:
        total = session.scalar(select(func.count()).select_from(query.subquery()))
        entries = []
        if offset < total:
            rows = session.execute(
                query.order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc())
                .offset(offset)
                .limit(page_size)
            ).mappings()
            entries = [ActivityEntry.model_validate(row) for row in rows]

    response.headers["Cache-Control"] = "no-store"
    return ListResponse[ActivityEntry](
        data=entries,
        meta=ListMeta(total=total, is_synthetic=False, data_sources=[]),
    )


@router.get("/ping")
def ping() -> SuccessResponse[dict[str, str]]:
    return SuccessResponse(
        data={"status": "ok"}, meta=ResponseMeta(is_synthetic=False, data_sources=[])
    )


router.include_router(datasets_router)
router.include_router(predictions_router)
