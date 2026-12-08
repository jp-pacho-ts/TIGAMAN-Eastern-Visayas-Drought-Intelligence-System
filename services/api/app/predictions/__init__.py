"""Provider contract and demonstration implementation for drought predictions."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from functools import cache
from hashlib import sha256
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel
from tigaman_climate import classify_spi3, knn_derived_class, models_agree

from app.core.config import Settings

ProviderName = Literal["mock", "sklearn", "sklearn-h2"]
H2_PROVIDER = "sklearn-h2"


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


def month_plus(month: date, n: int) -> date:
    for _ in range(n):
        month = next_month(month)
    return month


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


FeatureLookup = Callable[[str, date], dict | None]
NO_ARTIFACTS = "no trained artifacts in MODEL_ARTIFACT_DIR"


@cache
def load_bundle(artifact_dir: Path, pins: tuple[tuple[str, str], ...] = ()) -> dict:
    """Checksum-verified model bundle, loaded once per directory. Raises ArtifactError."""
    # Deferred import: scikit-learn is only needed when the sklearn provider is selected.
    from app.predictions import model_bundle

    if not (artifact_dir / "model_metadata.json").exists():
        raise model_bundle.ArtifactError(NO_ARTIFACTS)
    bundle = model_bundle.load(artifact_dir, dict(pins) or None)
    self_test(bundle, artifact_dir)
    return bundle


def self_test(bundle: dict, artifact_dir: Path) -> None:
    """Fixed sample inputs must reproduce the training run's outputs, or the bundle is refused."""
    import json

    from app.predictions import model_bundle

    def read(name: str):
        return json.loads((artifact_dir / name).read_text(encoding="utf-8"))

    got = model_bundle.predict(bundle, read("inference_sample.json"))
    want = read("inference_expected.json")
    for g, w in zip(got, want, strict=True):
        if g["decision_tree_class"] != w["decision_tree_class"] or (
            abs(g["knn_predicted_spi3"] - w["knn_predicted_spi3"]) > 1e-6
        ):
            raise model_bundle.ArtifactError(
                f"self-test failed for {w['province_id']} {w['forecast_month']}: "
                "outputs differ from inference_expected.json"
            )


def month_end(month: date) -> date:
    return next_month(month) - timedelta(days=1)


class SklearnPredictionProvider:
    """Trained Decision Tree and KNN from the reviewed bundle in MODEL_ARTIFACT_DIR.

    horizon=2 uses MODEL_H2_ARTIFACT_DIR: same features, target two months after the data month.
    """

    def __init__(
        self,
        settings: Settings,
        features: FeatureLookup | None = None,
        horizon: int = 1,
    ) -> None:
        artifact_dir = (
            settings.model_artifact_dir
            if horizon == 1
            else settings.model_h2_artifact_dir
        )
        if artifact_dir is None:
            raise ProviderUnavailable("MODEL_H2_ARTIFACT_DIR is not set")
        self.horizon = horizon
        self.name: ProviderName = "sklearn" if horizon == 1 else H2_PROVIDER
        self.dir = Path(artifact_dir).resolve()
        pins = (
            settings.model_pinned_sha256
            if horizon == 1
            else settings.model_h2_pinned_sha256
        )
        self.pins = tuple(sorted(pins.items()))
        self.features = features

    def bundle(self) -> dict:
        from app.predictions.model_bundle import ArtifactError

        try:
            return load_bundle(self.dir, self.pins)
        except ArtifactError as exc:
            raise ProviderUnavailable(str(exc)) from exc

    def status(self) -> ProviderStatus:
        try:
            self.bundle()
        except ProviderUnavailable as exc:
            return ProviderStatus(
                provider="sklearn", status="unavailable", reason=str(exc)
            )
        return ProviderStatus(provider="sklearn", status="available")

    def predict(self, province_code: str, observation_month: date) -> PredictionResult:
        from app.predictions import model_bundle

        bundle = self.bundle()
        record = (
            self.features(province_code, observation_month) if self.features else None
        )
        if record is None:
            raise MissingObservation("Model features are unavailable for this month")
        forecast = month_plus(observation_month, self.horizon)
        out = model_bundle.predict(
            bundle,
            [
                record
                | {
                    "forecast_month": forecast.isoformat()[:7],
                    "data_cutoff": month_end(observation_month).isoformat(),
                }
            ],
        )[0]
        spi3 = Decimal(f"{out['knn_predicted_spi3']:.3f}")
        knn_class = knn_derived_class(
            spi3
        )  # from the stored (rounded) value, as the DB check does
        assert knn_class is not None
        return PredictionResult(
            province=province_code,
            forecast_month=forecast,
            issued_at=datetime.now(UTC),
            data_cutoff=month_end(observation_month),
            decision_tree_class=out["decision_tree_class"],
            knn_predicted_spi3=spi3,
            knn_derived_class=knn_class,
            models_agree=bool(out["decision_tree_class"] == knn_class),
            provider=self.name,
            model_versions=ModelVersions(
                dt=out["decision_tree_model_version"], knn=out["knn_model_version"]
            ),
            is_synthetic=False,
        )


def select_provider(
    settings: Settings, lookup: InputLookup, features: FeatureLookup | None = None
) -> PredictionProvider:
    if settings.prediction_provider == "sklearn":
        return SklearnPredictionProvider(settings, features)
    return MockPredictionProvider(lookup)
