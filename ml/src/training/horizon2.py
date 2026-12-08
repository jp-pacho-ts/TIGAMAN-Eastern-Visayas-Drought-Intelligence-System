"""Two-months-ahead models: same features, same grids, same expanding folds; the target moves one month later.

A row with data month t keeps every feature of the 1-month dataset (they are all known on the issue date, the 1st
of t+1), except month_sin/cos, which describe the target month t+2. The target is the SPI-3 class / value of t+2.
Tuning folds validate 2016-2020, the final fit uses target months up to 2020-12, and 2021-2025 is scored once
against persistence ("t+2 = SPI-3 of t"). Writes a separate bundle next to the 1-month one.

    python -m src.training.horizon2 --bundle ../services/api/models/tigaman-v1 --out ../services/api/models/tigaman-v1-h2
"""

import argparse
import hashlib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone

from src.drought.classes import classify
from src.evaluation.enso_holdout import EVENTS, pct, score, split
from src.evaluation.metrics import classification
from src.features.build import NUMERIC_FEATURES
from src.inference.predict import predict as run_predict
from src.training import models
from src.training.splits import expanding_folds

SEED = 42
VAL_YEARS = [2016, 2017, 2018, 2019, 2020]


def build(h1: pd.DataFrame) -> pd.DataFrame:
    """Shift the 1-month target one month later per province; recompute the target-month encoding."""
    df = h1.sort_values(["province_id", "date"]).copy()
    g = df.groupby("province_id")
    for col in ("target_class", "target_spi3"):
        df[col] = g[col].shift(-1)
    nxt = g["date"].shift(-1)
    # Only shift where the next row is the next calendar month (no gaps in the record).
    contiguous = nxt == df["date"] + pd.offsets.MonthBegin(1)
    df.loc[~contiguous, ["target_class", "target_spi3"]] = np.nan
    df["target_date"] = df["target_date"] + pd.offsets.MonthBegin(1)
    m = df["target_date"].dt.month
    df["month_sin"], df["month_cos"] = np.sin(2 * np.pi * m / 12), np.cos(2 * np.pi * m / 12)
    df["usable"] = df[NUMERIC_FEATURES + ["target_class", "target_spi3"]].notna().all(axis=1)
    return df


def fit(dev: pd.DataFrame, provinces: list[str]) -> dict:
    X, folds = dev[NUMERIC_FEATURES + ["province_id"]], expanding_folds(dev.target_date, VAL_YEARS)
    out = {}
    for key, pipe, grid, y, scoring in (
        ("decision_tree", models.decision_tree(NUMERIC_FEATURES, provinces, SEED), models.DT_GRID,
         dev.target_class.astype(int), models.MACRO_F1),
        ("knn", models.knn(NUMERIC_FEATURES, provinces), models.knn_grid(provinces), dev.target_spi3,
         "neg_root_mean_squared_error"),
    ):
        best, cv = models.tune(pipe, grid, X, y, folds, scoring)
        out[key] = {"model": clone(pipe).set_params(**best).fit(X, y), "best": best,
                    "cv_score": float(cv.mean_test_score.iloc[0]), "cv_std": float(cv.std_test_score.iloc[0])}
    return out


def plain(best: dict) -> dict:
    return {k: ("onehot" if k == "prep__prov" and not isinstance(v, str) else v) for k, v in best.items()}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--report", type=Path, default=Path("reports/horizon2_report.md"))
    a = ap.parse_args()
    meta = json.loads((a.bundle / "model_metadata.json").read_text(encoding="utf-8"))
    h1 = pd.read_csv(a.bundle / "tigaman_ml_dataset.csv", parse_dates=["date", "target_date"])
    df = build(h1)
    use = df[df.usable]
    provinces = sorted(df.province_id.unique())
    dev = use[use.target_date <= "2020-12-01"].sort_values(["target_date", "province_id"]).reset_index(drop=True)
    test = use[use.target_date.between("2021-01-01", "2025-12-01")]
    fitted = fit(dev, provinces)
    Xt = test[NUMERIC_FEATURES + ["province_id"]]
    dt_pred = fitted["decision_tree"]["model"].predict(Xt)
    knn_spi = fitted["knn"]["model"].predict(Xt)
    res = score(test, dt_pred, knn_spi)
    dt_test = classification(test.target_class.astype(int), dt_pred)
    knn_test = classification(test.target_class.astype(int), classify(knn_spi).astype(int))

    # El Niño holdouts with the h=2 hyperparameters fixed (same method as enso_holdout.py).
    enso = []
    cols = NUMERIC_FEATURES + ["province_id"]
    for ev, year in EVENTS.items():
        tr, te = split(use, year)
        dt = clone(fitted["decision_tree"]["model"]).fit(tr[cols], tr.target_class.astype(int))
        kn = clone(fitted["knn"]["model"]).fit(tr[cols], tr.target_spi3)
        enso.append({"event": ev, **score(te, dt.predict(te[cols]), kn.predict(te[cols]))})

    # Bundle: same layout as the 1-month bundle, models and metadata replaced.
    a.out.mkdir(parents=True, exist_ok=True)
    for name in ("decision_tree_classifier.joblib", "knn_regressor.joblib"):
        key = "decision_tree" if name.startswith("decision") else "knn"
        joblib.dump(fitted[key]["model"], a.out / name)
    for name in ("spi3_parameters.json", "climate_with_spi3.csv", "feature_schema.json"):
        shutil.copy(a.bundle / name, a.out / name)
    df.to_csv(a.out / "tigaman_ml_dataset.csv", index=False)
    today = datetime.now(UTC)
    meta2 = json.loads(json.dumps(meta))
    meta2.update({"version": meta["version"] + "-h2", "trained_at": today.isoformat(timespec="seconds"),
                  "forecast_horizon": 2,
                  "periods_by_target_month": {"final_fit": [f"{dev.target_date.min():%Y-%m}", "2020-12"],
                                              "validation_folds_years": VAL_YEARS, "test": ["2021-01", "2025-12"]}})
    meta2["baselines_test"] = {"persistence": {"drought_recall": res["persistence_drought_recall"],
                                               "macro_f1": res["persistence_macro_f1"], "rmse": res["persistence_rmse"]}}
    stamp = today.strftime("%Y%m%d")
    for key, ver, test_metrics, sel in (("decision_tree", "dt-h2-1.0.0", dt_test, "macro-F1"),
                                        ("knn", "knn-h2-1.0.0", knn_test, "RMSE")):
        m = meta2["models"][key]
        m.update({"version": f"{ver}+{stamp}", "hyperparameters": plain(fitted[key]["best"]),
                  "test": {**test_metrics, "drought_recall": res[f"{'dt' if key == 'decision_tree' else 'knn'}_drought_recall"]},
                  "selection_metric": f"{sel} (expanding-window CV)"})
        m["name"] = m["name"] + " (2 months ahead)"
    meta2["models"]["knn"]["test"]["rmse"] = res["knn_rmse"]
    meta2["limitations"] = list(meta.get("limitations", [])) + [
        "Two-months-ahead forecast: one more month of unknown rainfall than the 1-month models, so less reliable."]
    (a.out / "model_metadata.json").write_text(json.dumps(meta2, indent=2, default=str), encoding="utf-8")

    # Self-test files for the API: latest inference rows (data month = last month with features).
    last = df[df[NUMERIC_FEATURES].notna().all(axis=1)].date.max()
    rows = df[df.date == last]
    sample = [{**{f: float(r[f]) for f in NUMERIC_FEATURES}, "province_id": r.province_id,
               "forecast_month": f"{last + pd.offsets.MonthBegin(2):%Y-%m}",
               "data_cutoff": f"{last + pd.offsets.MonthEnd(0):%Y-%m-%d}"} for _, r in rows.iterrows()]
    (a.out / "inference_sample.json").write_text(json.dumps(sample, indent=2), encoding="utf-8")
    sums = {p.relative_to(a.out).as_posix(): sha(p) for p in sorted(a.out.rglob("*"))
            if p.is_file() and p.name not in ("artifact_checksums.json", "inference_expected.json") and "__pycache__" not in p.parts}
    (a.out / "artifact_checksums.json").write_text(json.dumps({"algorithm": "sha256", "files": sums}, indent=2), encoding="utf-8")
    bundle = {"meta": meta2, "models": {"decision_tree": fitted["decision_tree"]["model"], "knn": fitted["knn"]["model"]}}
    expected = run_predict(bundle, sample, issued_at="2000-01-01T00:00:00+00:00")
    (a.out / "inference_expected.json").write_text(json.dumps(expected, indent=2), encoding="utf-8")
    sums["inference_expected.json"] = sha(a.out / "inference_expected.json")
    (a.out / "artifact_checksums.json").write_text(json.dumps({"algorithm": "sha256", "files": sums}, indent=2), encoding="utf-8")

    h1m = meta["models"]
    L = ["# Two-months-ahead models (h=2)", "",
         f"Final fit: {len(dev)} rows, target months {dev.target_date.min():%Y-%m}..2020-12. Test: {len(test)} rows, 2021-2025.",
         "Same features, grids and expanding folds (2016-2020) as the 1-month models; only the target is one month later.", "",
         "## Chosen hyperparameters", "",
         f"- Decision Tree: `{plain(fitted['decision_tree']['best'])}` (CV macro-F1 {fitted['decision_tree']['cv_score']:.3f})",
         f"- KNN: `{plain(fitted['knn']['best'])}` (CV RMSE {-fitted['knn']['cv_score']:.3f})", "",
         "## Test 2021-2025", "",
         "| Metric | DT h=2 | KNN h=2 | Persistence h=2 | DT h=1 | KNN h=1 |", "|---|---|---|---|---|---|",
         f"| Drought rows | {res['drought_rows']} | | | | |",
         f"| Drought recall | {pct(res['dt_drought_recall'])} | {pct(res['knn_drought_recall'])} | {pct(res['persistence_drought_recall'])} | "
         f"{pct(h1m['decision_tree']['test'].get('drought_recall'))} | {pct(h1m['knn']['test'].get('drought_recall'))} |",
         f"| False alarms | {pct(res['dt_false_alarm'])} | {pct(res['knn_false_alarm'])} | {pct(res['persistence_false_alarm'])} | | |",
         f"| Macro-F1 | {res['dt_macro_f1']:.3f} | {res['knn_macro_f1']:.3f} | {res['persistence_macro_f1']:.3f} | "
         f"{h1m['decision_tree']['test']['macro_f1']:.3f} | |",
         f"| KNN RMSE | | {res['knn_rmse']:.3f} | {res['persistence_rmse']:.3f} | | {h1m['knn']['test'].get('rmse', float('nan')):.3f} |", "",
         "## El Niño holdouts (h=2 hyperparameters fixed)", "",
         "| Event | Drought rows | DT recall | KNN recall | Persist. recall | DT severe | KNN severe | Persist. severe |",
         "|---|---|---|---|---|---|---|---|"]
    for e in enso:
        L.append(f"| {e['event']} | {e['drought_rows']} | {pct(e['dt_drought_recall'])} | {pct(e['knn_drought_recall'])} | "
                 f"{pct(e['persistence_drought_recall'])} | {pct(e['dt_severe_recall'])} | {pct(e['knn_severe_recall'])} | "
                 f"{pct(e['persistence_severe_recall'])} |")
    L += ["", "Few drought rows: differences of a few points are noise. No significance test was run.", ""]
    a.report.write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
