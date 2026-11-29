from collections.abc import AsyncIterator
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, insert, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.core.auth import auth_session, require_admin
from app.core.dataset_csv import DatasetRow, RowError, read_csv, validate_rows
from app.core.errors import APIError
from app.core.responses import ResponseMeta, SuccessResponse
from app.db.models import ActivityLog, ClimateRecord, IngestionRun, Province, User

router = APIRouter()
Admin = Annotated[User, Depends(require_admin)]
Page = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=500)]


class ListMeta(ResponseMeta):
    total: int


class ListResponse[T](SuccessResponse[list[T]]):
    meta: ListMeta


class ValidationResult(BaseModel):
    ingestion_run_id: int
    total: int
    accepted: int
    rejected: int
    errors: list[RowError]
    preview: list[DatasetRow]


class ImportRequest(BaseModel):
    ingestion_run_id: int = Field(gt=0, le=2**63 - 1)
    allow_partial: bool = False


class ImportResult(BaseModel):
    ingestion_run_id: int
    status: Literal["imported"] = "imported"
    imported: int


class ClimateEntry(DatasetRow):
    id: int
    is_synthetic: Literal[False] = False
    available_at: datetime
    ingestion_run_id: int | None


class RunEntry(BaseModel):
    id: int
    filename: str
    status: Literal["validated", "imported", "failed"]
    total: int
    accepted: int
    rejected: int
    created_by: UUID
    created_at: datetime


def audit(session: Session, user: User, action: str, **metadata: object) -> None:
    session.add(ActivityLog(user_id=user.id, action=action, metadata_json=metadata))


def audit_validation_failure(request: Request, user: User, code: str) -> None:
    with auth_session(request) as session, session.begin():
        audit(session, user, "datasets_validate", error=code)


def multipart_error() -> APIError:
    return APIError(
        422, "VALIDATION_ERROR", "Expected a multipart CSV in the file field"
    )


def payload_too_large() -> APIError:
    return APIError(413, "PAYLOAD_TOO_LARGE", "CSV upload exceeds the size limit")


async def read_upload(request: Request) -> tuple[str, bytes]:
    limit = request.app.state.settings.csv_max_bytes
    if (
        request.headers.get("content-type", "").split(";", 1)[0].lower()
        != "multipart/form-data"
    ):
        raise multipart_error()

    async def bounded_stream() -> AsyncIterator[bytes]:
        size = 0
        async for chunk in request.stream():
            size += len(chunk)
            # Allow room for the multipart boundary and part headers.
            if size > limit + 16_384:
                raise payload_too_large()
            yield chunk

    try:
        form = await MultiPartParser(
            request.headers, bounded_stream(), max_files=1, max_fields=0
        ).parse()
    except MultiPartException:
        raise multipart_error() from None
    try:
        upload = form.get("file")
        if not isinstance(upload, UploadFile):
            raise multipart_error()
        if upload.size is not None and upload.size > limit:
            raise payload_too_large()
        filename = (upload.filename or "upload.csv").replace("\x00", "")
        return filename, await upload.read()
    finally:
        await form.close()


def stage_upload(
    request: Request, user: User, filename: str, content: bytes
) -> ValidationResult:
    rows = read_csv(content)
    with auth_session(request) as session, session.begin():
        accepted, errors = validate_rows(session, rows)
        run = IngestionRun(
            filename=filename,
            status="validated",
            total=len(rows),
            accepted=len(accepted),
            rejected=len(rows) - len(accepted),
            created_by=user.id,
            errors={
                "rows": [error.model_dump(mode="json") for error in errors],
                "accepted": [row.model_dump(mode="json") for row in accepted],
            },
        )
        session.add(run)
        session.flush()
        audit(session, user, "datasets_validate", ingestion_run_id=run.id)
        return ValidationResult(
            ingestion_run_id=run.id,
            total=run.total,
            accepted=run.accepted,
            rejected=run.rejected,
            errors=errors[:50],
            preview=accepted[:20],
        )


@router.post(
    "/datasets/validate",
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": ["file"],
                        "properties": {"file": {"type": "string", "format": "binary"}},
                    }
                }
            },
        }
    },
)
async def validate_dataset(
    request: Request, user: Admin
) -> SuccessResponse[ValidationResult]:
    try:
        filename, content = await read_upload(request)
        result = await run_in_threadpool(stage_upload, request, user, filename, content)
    except APIError as error:
        await run_in_threadpool(audit_validation_failure, request, user, error.code)
        raise
    return SuccessResponse(
        data=result, meta=ResponseMeta(is_synthetic=False, data_sources=[])
    )


def insert_staged_rows(session: Session, run: IngestionRun) -> None:
    rows = [DatasetRow.model_validate(row) for row in run.errors["accepted"]]
    provinces = dict(session.execute(select(Province.code, Province.id)).all())
    if rows:
        session.execute(
            insert(ClimateRecord).values(available_at=func.now()),
            [
                {
                    "province_id": provinces.get(row.province_code),
                    "observation_month": date.fromisoformat(
                        f"{row.observation_month}-01"
                    ),
                    "rainfall_mm": row.rainfall_mm,
                    "spi3": row.spi3,
                    "drought_class": row.drought_class,
                    "data_source": row.data_source,
                    "is_synthetic": False,
                    "ingestion_run_id": run.id,
                }
                for row in rows
            ],
        )


@router.post("/datasets/import")
def import_dataset(
    request: Request, user: Admin, body: ImportRequest
) -> SuccessResponse[ImportResult]:
    error = None
    with auth_session(request) as session, session.begin():
        run = session.get(IngestionRun, body.ingestion_run_id, with_for_update=True)
        if run is None:
            error = APIError(404, "NOT_FOUND", "Ingestion run not found")
        elif run.status != "validated":
            error = APIError(409, "CONFLICT", "Ingestion run must be validated")
        elif not isinstance(run.errors, dict) or "accepted" not in run.errors:
            error = APIError(409, "CONFLICT", "Ingestion run has no staged dataset")
        elif run.rejected and not body.allow_partial:
            error = APIError(409, "CONFLICT", "Ingestion run has rejected rows")
        else:
            try:
                # Keep the outer row lock while rolling back failed climate writes.
                with session.begin_nested():
                    insert_staged_rows(session, run)
                    run.status = "imported"
            except IntegrityError:
                run.status = "failed"
                error = APIError(
                    409, "CONFLICT", "Import conflicts with the current database"
                )
            except SQLAlchemyError:
                run.status = "failed"
                error = APIError(500, "INTERNAL_SERVER_ERROR", "Dataset import failed")
            else:
                result = ImportResult(ingestion_run_id=run.id, imported=run.accepted)
        audit(
            session,
            user,
            "datasets_import",
            ingestion_run_id=body.ingestion_run_id,
            outcome=error.code if error else "imported",
        )
    if error:
        raise error
    return SuccessResponse(
        data=result, meta=ResponseMeta(is_synthetic=False, data_sources=[])
    )


@router.get("/datasets")
def list_datasets(
    request: Request, user: Admin, page: Page = 1, page_size: PageSize = 50
) -> ListResponse[ClimateEntry]:
    real = ClimateRecord.is_synthetic.is_(False)
    offset = (page - 1) * page_size
    with auth_session(request) as session, session.begin():
        total = session.scalar(
            select(func.count()).select_from(ClimateRecord).where(real)
        )
        records = []
        if offset < total:
            rows = session.execute(
                select(ClimateRecord, Province.code)
                .join(Province)
                .where(real)
                .order_by(
                    ClimateRecord.observation_month.desc(), ClimateRecord.id.desc()
                )
                .offset(offset)
                .limit(page_size)
            )
            records = [
                ClimateEntry(
                    id=row.id,
                    province_code=code,
                    observation_month=row.observation_month.isoformat()[:7],
                    rainfall_mm=row.rainfall_mm,
                    spi3=row.spi3,
                    drought_class=row.drought_class,
                    data_source=row.data_source,
                    available_at=row.available_at,
                    ingestion_run_id=row.ingestion_run_id,
                )
                for row, code in rows
            ]
        audit(session, user, "datasets_list", page=page, page_size=page_size)
    return ListResponse(
        data=records,
        meta=ListMeta(
            is_synthetic=False,
            data_sources=sorted({row.data_source for row in records}),
            total=total,
        ),
    )


@router.get("/ingestion-runs")
def list_ingestion_runs(
    request: Request, user: Admin, page: Page = 1, page_size: PageSize = 50
) -> ListResponse[RunEntry]:
    offset = (page - 1) * page_size
    with auth_session(request) as session, session.begin():
        total = session.scalar(select(func.count()).select_from(IngestionRun))
        runs = []
        if offset < total:
            rows = session.scalars(
                select(IngestionRun)
                .order_by(IngestionRun.created_at.desc(), IngestionRun.id.desc())
                .offset(offset)
                .limit(page_size)
            )
            runs = [RunEntry.model_validate(row, from_attributes=True) for row in rows]
        audit(session, user, "ingestion_runs_list", page=page, page_size=page_size)
    return ListResponse(
        data=runs, meta=ListMeta(is_synthetic=False, data_sources=[], total=total)
    )
