"""Provider contract and demonstration implementation for drought predictions."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from hashlib import sha256
from typing import Literal, Protocol

from pydantic import BaseModel
from tigaman_climate import classify_spi3, knn_derived_class, models_agree

from app.core.config import Settings

ProviderName = Literal["mock", "sklearn"]


class ModelVersions(BaseModel):
    dt: str | None
    knn: str | None


@dataclass(frozen=True)
class PredictionResult:
    province: str
    forecast_month: date
    issued_at: datetime
    data_cutoff: date
    decision_tree_class: int
    knn_predicted_spi3: Decimal
    knn_derived_class: int
    models_agree: bool
    provider: ProviderName
    model_versions: ModelVersions | None
    is_synthetic: bool


class ProviderStatus(BaseModel):
    provider: ProviderName
    status: Literal["available", "unavailable"]
    reason: str | None = None


class PredictionProvider(Protocol):
    def predict(
        self, province_code: str, observation_month: date
    ) -> PredictionResult: ...

    def status(self) -> ProviderStatus: ...


class ProviderUnavailable(Exception):
    pass


class MissingObservation(Exception):
    pass


@dataclass(frozen=True)
class PredictionInputs:
    spi3: Decimal
    oni: Decimal | None
    available_at: datetime


InputLookup = Callable[[str, date], PredictionInputs | None]


def next_month(month: date) -> date:
    return date(month.year + month.month // 12, month.month % 12 + 1, 1)


class MockPredictionProvider:
    """Generate synthetic demonstrations using deterministic logic without ML."""

    def __init__(self, lookup: InputLookup) -> None:
        self.lookup = lookup

    def status(self) -> ProviderStatus:
        return ProviderStatus(provider="mock", status="available")

    def predict(self, province_code: str, observation_month: date) -> PredictionResult:
        inputs = self.lookup(province_code, observation_month)
        if inputs is None:
            raise MissingObservation("Observed SPI-3 is unavailable for this month")

        digest = sha256(
            f"{province_code}:{observation_month.isoformat()}".encode()
        ).digest()
        noise = (int.from_bytes(digest[:4], "big") / (2**32 - 1) - 0.5) * 0.7
        estimated_spi3 = (
            0.85 * float(inputs.spi3) - 0.2 * float(inputs.oni or 0) + noise
        )
        spi3 = Decimal(f"{max(-5.0, min(5.0, estimated_spi3)):.3f}")
        knn_class = knn_derived_class(spi3)
        dt_class = knn_class
        # Use independent hash bytes to vary the illustrative decision tree output.
        if digest[4] < 51:
            dt_class = classify_spi3(-5 if knn_class == classify_spi3(0) else 0)
        agreement = models_agree(dt_class, knn_class)
        assert knn_class is not None and dt_class is not None and agreement is not None
        return PredictionResult(
            province=province_code,
            forecast_month=next_month(observation_month),
            issued_at=inputs.available_at,
            data_cutoff=inputs.available_at.astimezone(UTC).date(),
            decision_tree_class=dt_class,
            knn_predicted_spi3=spi3,
            knn_derived_class=knn_class,
            models_agree=agreement,
            provider="mock",
            model_versions=None,
            is_synthetic=True,
        )


class SklearnPredictionProvider:
    reason = "no trained artifacts in MODEL_ARTIFACT_DIR"

    def status(self) -> ProviderStatus:
        return ProviderStatus(
            provider="sklearn", status="unavailable", reason=self.reason
        )

    def predict(self, province_code: str, observation_month: date) -> PredictionResult:
        raise ProviderUnavailable(self.reason)


def select_provider(settings: Settings, lookup: InputLookup) -> PredictionProvider:
    if settings.prediction_provider == "sklearn":
        return SklearnPredictionProvider()
    return MockPredictionProvider(lookup)
