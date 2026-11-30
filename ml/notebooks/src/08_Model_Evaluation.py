# %% [markdown]
# # 08 — Model evaluation on the untouched test period
#
# **Purpose.** Score the final models once on test target months 2021–2025, against persistence and climatology
# baselines, and run the ENSO ablation comparison. Run this notebook **after** model selection is final;
# do not go back and change models because of these numbers.
#
# **Baselines.** Persistence: next month's class/SPI-3 = this month's. Climatology: SPI-3 = 0, class = No drought
# (the expected value of a standardised index). Persistence is strong for SPI-3 because consecutive 3-month
# windows share two months of rainfall.
#
# **Inputs.** `data/processed/tigaman_ml_dataset.csv`, `models/*.joblib`, `models/ablation/*.joblib`.
# **Outputs.** `evaluation/model_evaluation.json`, `evaluation/test_predictions.csv`,
# `reports/evaluation_report.md`, `reports/figures/08_*.png`.

# %% SETUP

# %%
import json
import joblib  # loads only artifacts produced by notebooks 06–07 in this project's Drive folder
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from src.drought import classes
from src.evaluation.metrics import classification, regression, regression_by

ds = pd.read_csv(path("data", "processed", "tigaman_ml_dataset.csv"), parse_dates=["date", "target_date"])
test = ds[ds.usable & (ds.split == "test")].sort_values(["target_date", "province_id"]).reset_index(drop=True)
sel_dt = json.loads(path("models", "selection_decision_tree.json").read_text())
sel_knn = json.loads(path("models", "selection_knn.json").read_text())
M = {
    ("dt", "with_enso"): joblib.load(path("models", "decision_tree_classifier.joblib")),
    ("dt", "no_enso"): joblib.load(path("models", "ablation", "decision_tree_classifier_no_enso.joblib")),
    ("knn", "with_enso"): joblib.load(path("models", "knn_regressor.joblib")),
    ("knn", "no_enso"): joblib.load(path("models", "ablation", "knn_regressor_no_enso.joblib")),
}
yc, ys = test.target_class.astype(int), test.target_spi3.astype(float)
print(f"test: {len(test)} rows, {test.target_date.nunique()} target months "
      f"({test.target_date.min():%Y-%m} to {test.target_date.max():%Y-%m})")

# %%
R = {"test_period": [f"{test.target_date.min():%Y-%m}", f"{test.target_date.max():%Y-%m}"], "n_test": len(test),
     "test_class_support": {classes.LABELS[c]: int((yc == c).sum()) for c in classes.CLASS_IDS}}
for fs in ("with_enso", "no_enso"):
    feats = sel_dt[fs]["features"]
    p_dt = M[("dt", fs)].predict(test[feats])
    p_knn = M[("knn", fs)].predict(test[sel_knn[fs]["features"]])
    k_cls = classes.classify(p_knn).astype(int)
    R[fs] = {"decision_tree": classification(yc, p_dt), "knn_regression": regression(ys, p_knn),
             "knn_derived_class": classification(yc, k_cls),
             "models_agree_rate": float(np.mean(p_dt == k_cls.to_numpy()))}
    if fs == "with_enso":
        test["dt_class"], test["knn_spi3"], test["knn_class"] = p_dt, p_knn, k_cls.to_numpy()

persist_cls = test.drought_class.astype(int)
R["baselines"] = {
    "persistence": {"classification": classification(yc, persist_cls), "regression": regression(ys, test.spi3)},
    "climatology": {"classification": classification(yc, np.zeros(len(test), int)), "regression": regression(ys, np.zeros(len(test)))},
}

def row(name, c=None, r=None):
    return {"model": name, "macro_f1": c and c["macro_f1"], "accuracy": c and c["accuracy"],
            "drought_recall": c and c["drought_recall"], "rmse": r and r["rmse"], "mae": r and r["mae"], "r2": r and r["r2"]}

table = pd.DataFrame([
    row("Decision Tree (ENSO)", R["with_enso"]["decision_tree"]),
    row("Decision Tree (no ENSO)", R["no_enso"]["decision_tree"]),
    row("KNN (ENSO)", R["with_enso"]["knn_derived_class"], R["with_enso"]["knn_regression"]),
    row("KNN (no ENSO)", R["no_enso"]["knn_derived_class"], R["no_enso"]["knn_regression"]),
    row("Persistence", R["baselines"]["persistence"]["classification"], R["baselines"]["persistence"]["regression"]),
    row("Climatology", R["baselines"]["climatology"]["classification"], R["baselines"]["climatology"]["regression"]),
]).set_index("model").astype(float).round(3)
table

# %% [markdown]
# ## Per-class results, confusion matrices, provincial and drought-month errors

# %%
FIG = path("reports", "figures", "x").parent
def cm_plot(cm, title, fname):
    fig, ax = plt.subplots(figsize=(4.8, 4.2))
    m = np.array(cm["matrix"])
    ax.imshow(m, cmap="Greens")
    short = ["None", "Mod.", "Sev.", "Ext."]
    ax.set_xticks(range(4), short); ax.set_yticks(range(4), short)
    for i in range(4):
        for j in range(4):
            ax.text(j, i, m[i, j], ha="center", va="center", color="black")
    ax.set(xlabel="Predicted", ylabel="Observed", title=title)
    fig.savefig(FIG / fname, dpi=200, bbox_inches="tight")

cm_plot(R["with_enso"]["decision_tree"]["confusion_matrix"], "Decision Tree, test", "08_cm_decision_tree.png")
cm_plot(R["with_enso"]["knn_derived_class"]["confusion_matrix"], "KNN-derived class, test", "08_cm_knn.png")
cm_plot(R["baselines"]["persistence"]["classification"]["confusion_matrix"], "Persistence, test", "08_cm_persistence.png")

fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
lim = [min(ys.min(), test.knn_spi3.min()) - 0.2, max(ys.max(), test.knn_spi3.max()) + 0.2]
axes[0].scatter(ys, test.knn_spi3, s=8, alpha=0.6, color="#2F5D50"); axes[0].plot(lim, lim, color="grey", lw=0.8)
axes[0].set(xlabel="Observed SPI-3", ylabel="KNN predicted SPI-3", title="Actual vs predicted (test)", xlim=lim, ylim=lim)
(test.knn_spi3 - ys).plot.hist(bins=30, ax=axes[1], color="#2F5D50")
axes[1].set(xlabel="Residual (predicted − observed)", title="Residual distribution")
fig.savefig(FIG / "08_knn_actual_vs_predicted.png", dpi=200, bbox_inches="tight")

fig, ax = plt.subplots(figsize=(11, 3.5))
for p, g in test.groupby("province"):
    ax.plot(g.target_date, g.knn_spi3 - g.target_spi3, lw=0.8, label=p)
ax.axhline(0, color="grey", lw=0.6); ax.legend(fontsize=7, ncol=6); ax.set(title="KNN residuals over time", ylabel="SPI-3 residual")
fig.savefig(FIG / "08_knn_residual_timeseries.png", dpi=200, bbox_inches="tight")

by_prov = regression_by(test, "province", "target_spi3", "knn_spi3").round(3)
R["knn_by_province"] = by_prov.to_dict(orient="index")
dry = test[test.target_class >= 2]
R["severe_extreme_error"] = {
    "n": int(len(dry)),
    "knn": regression(dry.target_spi3, dry.knn_spi3) if len(dry) > 1 else None,
    "dt_detected_as_drought": float((dry.dt_class >= 1).mean()) if len(dry) else None,
    "knn_detected_as_drought": float((dry.knn_class >= 1).mean()) if len(dry) else None,
}
by_prov

# %%
out = test[["province_id", "province", "date", "target_date", "target_class", "target_spi3", "drought_class", "spi3",
            "dt_class", "knn_spi3", "knn_class"]].rename(columns={"date": "data_month", "drought_class": "persistence_class",
                                                                  "spi3": "persistence_spi3"})
out["models_agree"] = out.dt_class == out.knn_class
out.to_csv(path("evaluation", "test_predictions.csv"), index=False)
R["selection"] = {"decision_tree": sel_dt, "knn": sel_knn}
R["computed_at_commit"] = CODE_COMMIT
path("evaluation", "model_evaluation.json").write_text(json.dumps(R, indent=2, default=str))

# %%
def pc(c):
    return pd.DataFrame(c["per_class"]).T.round(3).to_markdown()

d_f1 = R["with_enso"]["decision_tree"]["macro_f1"] - R["no_enso"]["decision_tree"]["macro_f1"]
d_rmse = R["with_enso"]["knn_regression"]["rmse"] - R["no_enso"]["knn_regression"]["rmse"]
rep = f"""# TIGAMAN model evaluation report

Generated by `08_Model_Evaluation.ipynb` at code commit `{CODE_COMMIT}`. Every number below is computed from
`evaluation/test_predictions.csv` and the fitted models; none is typed by hand.

- Test target months: {R['test_period'][0]} to {R['test_period'][1]}, {R['n_test']} province-months
- Test class support: {R['test_class_support']}
- Models were selected with training/validation months only (1981–2020 targets) and refitted on them.

## Summary (test)

{table.to_markdown()}

Classification metrics for KNN are on classes derived from its SPI-3 prediction. RMSE/MAE/R² apply only to
SPI-3 predictions; accuracy and RMSE measure different things and are not compared with each other.

## ENSO ablation (with − without ENSO features)

- Decision Tree macro-F1 difference: {d_f1:+.3f}
- KNN RMSE difference: {d_rmse:+.3f} (negative = ENSO features reduced error)
- Decision Tree drought recall: {R['with_enso']['decision_tree']['drought_recall']} with ENSO vs {R['no_enso']['decision_tree']['drought_recall']} without

With {R['n_test']} test rows from {test.target_date.nunique()} months, small differences may not be meaningful;
no significance test was run.

## Decision Tree per class

{pc(R['with_enso']['decision_tree'])}

## KNN-derived class per class

{pc(R['with_enso']['knn_derived_class'])}

## Persistence per class

{pc(R['baselines']['persistence']['classification'])}

## KNN by province

{by_prov.to_markdown()}

## Severe and extreme target months

{json.dumps(R['severe_extreme_error'], indent=2, default=str)}

## Model agreement

Decision Tree and KNN-derived classes agree on {R['with_enso']['models_agree_rate']:.1%} of test rows. Agreement is
descriptive only and is not a calibrated confidence.
"""
path("reports", "evaluation_report.md").write_text(rep)
print(rep)
