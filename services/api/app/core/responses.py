from datetime import UTC, datetime

from pydantic import BaseModel, Field


class ResponseMeta(BaseModel):
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    is_synthetic: bool
    data_sources: list[str]


class SuccessResponse[DataT](BaseModel):
    data: DataT
    meta: ResponseMeta
