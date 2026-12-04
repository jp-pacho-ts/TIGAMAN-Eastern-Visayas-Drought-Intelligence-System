"""Unit tests on small hand-built inputs. These are test fixtures, never training data.
Run from ml/: python -m pytest -q tests"""

import json

import numpy as np
import pandas as pd
import pytest

from src.config import CONFIG, PROVINCES
from src.drought import classes, spi
from src.features.build import NUMERIC_FEATURES, build
from src.inference import predict as inf
from src.preprocessing.enso import anomaly_state, parse_oni, validate_oni
from src.preprocessing.merge import calendar, merge
from src.training.splits import assign, check, expanding_folds


def test_class_boundaries_exact():
    got = classes.classify([-0.99, -1.0, -1.49, -1.5, -1.99, -2.0, -3.5, 2.0]).tolist()
    assert got == [0, 1, 1, 2, 2, 3, 3, 0]


def test_missing_spi_is_never_no_drought():
    got = classes.classify([np.nan, np.inf, -np.inf, None])
    assert got.isna().all()
    assert classes.label(got).eq("No data").all()


ONI_TEXT = """ SEAS  YR   TOTAL   ANOM
  DJF 2020  27.00   0.50
  JFM 2020  27.10   0.60
  NDJ 2020  26.00  -1.20
"""


def test_oni_season_maps_to_centre_month_and_availability():
    df = parse_oni(ONI_TEXT, "test")
    assert df.date.dt.strftime("%Y-%m").tolist() == ["2020-01", "2020-02", "2020-12"]
    assert df.available_at.dt.strftime("%Y-%m-%d").tolist() == ["2020-03-01", "2020-04-01", "2021-02-01"]
    rep = validate_oni(df)
    assert "2020-03" in rep["missing_months"]
    assert anomaly_state(df.oni).tolist() == ["warm", "warm", "cool"]


def test_oni_duplicates_raise():
    df = parse_oni(ONI_TEXT + "  DJF 2020  27.00   0.50\n", "test")
    with pytest.raises(ValueError):
        validate_oni(df)


def _climate(months=40, provinces=("PH-BIL", "PH-LEY")):
    rows = []
    for k, p in enumerate(provinces):
        for i, d in enumerate(pd.date_range("2000-01-01", periods=months, freq="MS")):
            rows.append({"province_id": p, "province": p, "date": d, "rainfall_mm": 100.0 * (k + 1) + i,
                         "rainfall_3month": np.nan, "spi3": i / 10 - 1, "drought_class": 0})
    df = pd.DataFrame(rows)
    df["drought_class"] = classes.classify(df.spi3)
    return df


def _enso(start="1999-01-01", n=60):
    d = pd.date_range(start, periods=n, freq="MS")
    return pd.DataFrame({"date": d, "oni": np.arange(n) / 100, "available_at": d + pd.DateOffset(months=2)})


def test_lags_and_targets_stay_within_province():
    f = build(_climate(), _enso())
    ley = f[f.province_id == "PH-LEY"].reset_index(drop=True)
    assert np.isnan(ley.loc[0, "rainfall_lag1"])  # no borrowing from the previous province
    assert ley.loc[2, "rainfall_lag2"] == ley.loc[0, "rainfall"]
    assert ley.loc[0, "target_spi3"] == ley.loc[1, "spi3"]
    assert pd.isna(ley.iloc[-1]["target_spi3"])  # latest month kept as an inference row


def test_oni_never_uses_unpublished_values():
    f = build(_climate(), _enso())
    assert (f.available_at <= f.issue_date).all()
    # data month t -> issue t+1 -> latest published ONI is centred on t-1
    assert ((f.date - pd.DateOffset(months=1)) == f.oni_month).all()


def test_calendar_gap_rejected():
    c = _climate().drop(index=5)
    with pytest.raises(ValueError):
        build(c, _enso())


def test_merge_keeps_missing_months_missing():
    rain = pd.DataFrame({"province_id": ["PH-BIL"], "date": [pd.Timestamp("2000-02-01")], "rainfall_mm": [-3.0]})
    enso = pd.DataFrame({"date": pd.date_range("2000-01-01", periods=3, freq="MS"), "oni": [0.1, 0.2, 0.3]})
    df, rep = merge(rain, enso, PROVINCES, "2000-01", "2000-03")
    assert len(df) == 18 == rep["expected_rows"]
    assert rep["rainfall_invalid"] == 1 and df.rainfall_mm.isna().all()
    assert len(calendar(PROVINCES, "2000-01", "2000-12")) == 72


def test_spi_calibration_is_standard_normal_and_monotonic():
    rng = np.random.default_rng(0)
    d = pd.date_range("1981-01-01", "2010-12-01", freq="MS")
    df = pd.DataFrame({"province_id": "PH-BIL", "date": d, "acc": rng.gamma(2.0, 150.0, len(d))})
    params = spi.fit(df, "acc", 1981, 2010)
    s = spi.transform(df.acc.to_numpy(), df.date.dt.month, df.province_id, params)
    assert abs(s.mean()) < 0.1 and abs(s.std() - 1) < 0.1
    jan = df.date.dt.month == 1
    order = np.argsort(df.acc[jan].to_numpy())
    assert np.all(np.diff(s[jan.to_numpy()][order]) >= 0)
    assert np.isnan(spi.transform([np.nan], [1], ["PH-BIL"], params)[0])


def test_spi_needs_enough_calibration_years():
    d = pd.date_range("2001-01-01", "2010-12-01", freq="MS")
    df = pd.DataFrame({"province_id": "PH-BIL", "date": d, "acc": 100.0})
    with pytest.raises(ValueError):
        spi.fit(df, "acc", 2001, 2010)


def test_splits_disjoint_and_folds_expanding():
    td = pd.Series(pd.date_range("2014-01-01", "2022-12-01", freq="MS"))
    df = pd.DataFrame({"province_id": "PH-BIL", "target_date": td, "split": assign(td, CONFIG["split_by_target_date"])})
    rep = check(df)
    assert rep["validation"]["first"] == "2016-01" and rep["test"]["first"] == "2021-01"
    folds = expanding_folds(td[td.dt.year <= 2020], [2016, 2017])
    assert td[folds[0][0]].max() < td[folds[0][1]].min()
    assert len(folds[1][0]) > len(folds[0][0])


def test_inference_rejects_bad_input_and_missing_files(tmp_path):
    with pytest.raises(inf.ArtifactError):
        inf.load(tmp_path)
    meta = {"features": {"names": NUMERIC_FEATURES + ["province_id"]}, "provinces": {"PH-BIL": "Biliran"}}
    good = {f: 0.0 for f in NUMERIC_FEATURES} | {"province_id": "PH-BIL", "forecast_month": "2026-01",
                                                 "data_cutoff": "2025-12-31"}
    inf._validate(good, meta)
    for bad in ({**good, "province_id": "PH-XXX"}, {**good, "oni": float("nan")}, {**good, "spi3": "1"},
                {k: v for k, v in good.items() if k != "rainfall"}):
        with pytest.raises(inf.InputError):
            inf._validate(bad, meta)


def test_inference_classify_matches_contract():
    contract = json.loads(classes.CONTRACT_PATH.read_text())["classes"]
    for v in (-0.5, -1.0, -1.5, -2.0, -2.5):
        assert inf.classify(v, contract) == int(classes.classify([v])[0])
    assert inf.classify(float("nan"), contract) is None


def test_update_spi_for_new_months_equals_full_recompute():
    from src.update import build

    rng = np.random.default_rng(1)
    d = pd.date_range("1981-01-01", "2012-06-01", freq="MS")
    df = pd.DataFrame({"province_id": "PH-BIL", "date": d, "rainfall_mm": rng.gamma(2.0, 150.0, len(d))})
    df["acc"] = spi.accumulate(df, 3)
    params = spi.fit(df, "acc", 1981, 2010)
    full = spi.transform(df.acc.to_numpy(), df.date.dt.month, df.province_id, params)
    cut = d[-4]
    new = df[df.date >= cut][["province_id", "date", "rainfall_mm"]].assign(valid_grid_cells=1)
    oni = pd.DataFrame({"date": d, "oni": 0.0})
    out = build(df[df.date < cut], new, params, oni)
    assert np.allclose(out.spi3.to_numpy(), full[-4:])
    assert out.date.min() == cut and len(out) == 4
