from fastapi import APIRouter, Depends

from app.api.v1.admin_datasets import router as datasets_router
from app.api.v1.admin_predictions import router as predictions_router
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


router.include_router(datasets_router)
router.include_router(predictions_router)
