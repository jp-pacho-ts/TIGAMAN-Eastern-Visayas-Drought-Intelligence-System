import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException

from app.api.v1.admin import router as admin_router
from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router
from app.api.v1.public import router as public_router
from app.core.auth import LoginRateLimiter
from app.core.config import Settings
from app.core.errors import http_error, unexpected_error, validation_error
from app.db.connection import build_engine
from app.predictions import SklearnPredictionProvider


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else Settings()
    app = FastAPI(title="TIGAMAN API", version="0.1.0")
    app.state.settings = settings
    app.state.login_rate_limiter = LoginRateLimiter()
    app.state.engine = build_engine(settings.database_url, settings.libpq_dir)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_exception_handler(RequestValidationError, validation_error)
    app.add_exception_handler(HTTPException, http_error)
    app.add_exception_handler(Exception, unexpected_error)
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(public_router, prefix="/api/v1")
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(admin_router, prefix="/api/v1")
    if settings.prediction_provider == "sklearn":
        # Verify checksums and run the inference self-test at boot, not on the first request.
        status = SklearnPredictionProvider(settings).status()
        logging.getLogger("uvicorn.error").log(
            logging.INFO if status.status == "available" else logging.ERROR,
            "sklearn provider %s%s",
            status.status,
            f": {status.reason}" if status.reason else "",
        )
    return app


app = create_app()
