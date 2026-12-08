from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: str | None = Field(default=None, repr=False)
    test_database_url: str | None = Field(default=None, repr=False)
    jwt_secret: SecretStr | None = None
    jwt_ttl_minutes: int = 480
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]
    csv_max_bytes: int = 2_097_152
    prediction_provider: Literal["mock", "sklearn"] = "mock"
    model_artifact_dir: Path = Path("./models")
    # Optional two-months-ahead bundle; None = no 2-month forecasts.
    model_h2_artifact_dir: Path | None = None
    model_h2_pinned_sha256: dict[str, str] = {}
    # Reviewed SHA-256 per model file, e.g. {"knn_regressor.joblib": "<hash>"}; detects swapped files.
    model_pinned_sha256: dict[str, str] = {}
    api_base_url: str = "http://localhost:8000"
    libpq_dir: Path | None = Path("C:/Program Files/PostgreSQL/18/bin")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value
