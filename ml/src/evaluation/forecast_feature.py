"""Does a dynamical rainfall forecast (NMME, later SEAS5) as an extra feature beat the current models?

Same rows, same recorded hyperparameters, only the feature list changes, so any difference is the feature.
Rows are limited to target months that have the forecast (NMME hindcasts start 1991), so the baseline here is
retrained on 1991+ too and is not the production model. Two tests:
  A. train 1991-2020, test 2021-2025 (the thesis test period)
  B. leave-one-El-Niño-out for the strong events inside the forecast record
Writes reports/forecast_feature_report.md. Persistence ("next month = this month") is the bar to beat.

    python -m src.evaluation.forecast_feature --bundle ../services/api/models/tigaman-v1 --feature data/external/nmme_anom.csv
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from src.evaluation.enso_holdout import EVENTS, params, pct, score, split
from src.features.build import NUMERIC_FEATURES
from src.training.models import decision_tree, knn


def fit_predict(train: pd.DataFrame, test: pd.DataFrame, numeric: list[str], meta: dict, provinces: list[str]):
    cols = numeric + ["province_id"]
    dt = decision_tree(numeric, provinces, 42).set_params(**params(meta, "decision_tree"))
    dt.fit(train[cols], train.target_class.astype(int))
    kn = knn(numeric, provinces).set_params(**params(meta, "knn"))
    kn.fit(train[cols], train.target_spi3)
    return score(test, dt.predict(test[cols]), kn.predict(test[cols]))


def run(bundle: Path, feature_csv: Path) -> tuple[pd.DataFrame, str, int]:
    meta = json.loads((bundle / "model_metadata.json").read_text(encoding="utf-8"))
    df = pd.read_csv(bundle / "tigaman_ml_dataset.csv", parse_dates=["date", "target_date"])
    df = df[df.usable.astype(bool)]
    f = pd.read_csv(feature_csv, parse_dates=["target_date"])
    col = [c for c in f.columns if c.endswith("_anom")][0]
    df = df.merge(f[["province_id", "target_date", col]], on=["province_id", "target_date"], how="inner")
    df = df.dropna(subset=[col])
    provinces = sorted(df.province_id.unique())
    configs = {"baseline": NUMERIC_FEATURES, f"+{col}": NUMERIC_FEATURES + [col]}

    rows = []
    train = df[df.target_date.dt.year <= 2020]
    test = df[df.target_date.dt.year.between(2021, 2025)]
    for name, feats in configs.items():
        rows.append({"test": "2021-2025", "config": name, **fit_predict(train, test, feats, meta, provinces)})
    for ev, year in EVENTS.items():
        tr, te = split(df, year)
        if te.empty or len(te) < 36:  # event must lie inside the forecast record
            continue
        for name, feats in configs.items():
            rows.append({"test": f"El Niño {ev}", "config": name, **fit_predict(tr, te, feats, meta, provinces)})
    return pd.DataFrame(rows), col, len(df)


def report(res: pd.DataFrame, col: str, n: int) -> str:
    L = [
        f"# Forecast-rainfall feature test: `{col}`",
        "",
        f"Rows with the feature: {n} province-months. Hyperparameters fixed to the bundle's; only the feature list changes.",
        "Drought = SPI-3 ≤ −1.0, severe = SPI-3 ≤ −1.5. Bias > 0 means KNN predicted wetter than observed.",
        "",
        "| Test | Config | Drought rows | DT drought recall | KNN drought recall | Persist. drought recall | DT severe recall | KNN severe recall | Persist. severe recall | DT false alarms | KNN false alarms | DT macro-F1 | KNN RMSE | Persist. RMSE | KNN bias (drought) |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for _, r in res.iterrows():
        b = "n/a" if pd.isna(r.knn_bias_on_drought) else f"{r.knn_bias_on_drought:+.2f}"
        L.append(
            f"| {r.test} | {r.config} | {int(r.drought_rows)} | {pct(r.dt_drought_recall)} | {pct(r.knn_drought_recall)} | "
            f"{pct(r.persistence_drought_recall)} | {pct(r.dt_severe_recall)} | {pct(r.knn_severe_recall)} | "
            f"{pct(r.persistence_severe_recall)} | {pct(r.dt_false_alarm)} | {pct(r.knn_false_alarm)} | {r.dt_macro_f1:.3f} | "
            f"{r.knn_rmse:.3f} | {r.persistence_rmse:.3f} | {b} |"
        )
    L += ["", "Few drought rows per test: treat differences of a few points as noise. No significance test was run.", ""]
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", type=Path, required=True)
    ap.add_argument("--feature", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    res, col, n = run(a.bundle, a.feature)
    out = a.out or Path(f"reports/forecast_feature_{col}.md")
    out.write_text(report(res, col, n), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
