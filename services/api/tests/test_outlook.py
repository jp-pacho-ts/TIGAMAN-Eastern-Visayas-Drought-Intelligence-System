import numpy as np
from fastapi.testclient import TestClient
from scipy import stats

from app.core.config import Settings
from app.main import create_app
from app.predictions.outlook import fit_monthly, outlook, total_at

P = {"alpha": 4.0, "beta": 150.0, "n": 30, "n_zero": 0}


def test_class_probabilities_match_simulation():
    known, monthly = 60.0, (0.0, 2.0, 100.0)
    o = outlook(known, monthly, P, 3.09)
    rain = np.random.default_rng(1).gamma(2.0, 100.0, 400_000)
    spi = np.clip(
        stats.norm.ppf(stats.gamma.cdf(known + rain, 4.0, scale=150.0)), -3.09, 3.09
    )
    sim = [
        (spi > -1).mean(),
        ((spi <= -1) & (spi > -1.5)).mean(),
        ((spi <= -1.5) & (spi > -2)).mean(),
        (spi <= -2).mean(),
    ]
    assert np.allclose(o.class_probabilities, sim, atol=0.005)
    assert abs(sum(o.class_probabilities) - 1) < 1e-9
    assert np.allclose(o.spi3_quantiles, np.quantile(spi, [0.1, 0.5, 0.9]), atol=0.01)


def test_known_rain_above_threshold_means_no_drought():
    # Already more rain than the drought threshold: no amount of next-month rain can cause drought.
    o = outlook(total_at(-1.0, P) + 1, (0.0, 2.0, 100.0), P, 3.09)
    assert o.drought_probability == 0


def test_monthly_fit_keeps_zero_rain_share():
    q0, a, scale = fit_monthly([0.0] + [100.0 + i for i in range(29)])
    assert abs(q0 - 1 / 30) < 1e-9 and a > 0 and scale > 0


def test_outlook_unavailable_with_mock_provider():
    client = TestClient(create_app(Settings(_env_file=None, database_url=None)))
    app = client.app
    from app.api.v1.public import get_connection

    app.dependency_overrides[get_connection] = lambda: None
    data = client.get("/api/v1/predictions/outlook").json()["data"]
    assert data["status"] == "unavailable" and data["items"] == []
