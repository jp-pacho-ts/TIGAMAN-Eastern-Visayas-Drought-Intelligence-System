from fastapi import APIRouter, Depends

from app.core.auth import require_admin
from app.core.responses import ResponseMeta, SuccessResponse

router = APIRouter(
    prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)]
)


@router.get("/ping")
def ping() -> SuccessResponse[dict[str, str]]:
    return SuccessResponse(
        data={"status": "ok"}, meta=ResponseMeta(is_synthetic=False, data_sources=[])
    )
