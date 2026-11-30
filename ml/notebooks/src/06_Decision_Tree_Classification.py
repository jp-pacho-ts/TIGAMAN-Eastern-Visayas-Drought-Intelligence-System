# %% [markdown]
# # 06 — Decision Tree classification (next-month drought class)
#
# **Purpose.** Tune and fit `DecisionTreeClassifier` to predict `target_class`, with and without ENSO features
# (the ablation pair). Selection uses **only** training and validation target months; the test months
# (2021–2025) are not loaded into any fit or score here. Test evaluation happens once, in notebook 08.
#
# **Tuning.** Exhaustive grid (criterion, max_depth, min_samples_split, min_samples_leaf, class_weight) scored by
# macro-F1 over five expanding-window folds: fold *k* trains on all target months before year *y_k* and
# validates on year *y_k*, for *y_k* = 2016…2020. Folds split whole target months, so all six provinces of a
# month stay together. No oversampling; class weighting is part of the grid.
#
# **Inputs.** `data/processed/tigaman_ml_dataset.csv` (05).
# **Outputs.** `models/decision_tree_classifier.joblib`, `models/ablation/decision_tree_classifier_no_enso.joblib`,
# `models/selection_decision_tree.json`, `reports/tuning/dt_*.csv`, `reports/figures/06_*.png`.

# %% SETUP

# %%
import json
import joblib
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.base import clone
from sklearn.tree import plot_tree
from src.config import PROVINCE_IDS
from src.evaluation.metrics import classification
from src.features.build import ENSO_FEATURES, NUMERIC_FEATURES
from src.training import models
from src.training.splits import expanding_folds

ds = pd.read_csv(path("data", "processed", "tigaman_ml_dataset.csv"), parse_dates=["date", "target_date"])
dev = ds[ds.usable & ds.split.isin(["train", "validation"])].sort_values(["target_date", "province_id"]).reset_index(drop=True)
assert dev.target_date.max() <= pd.Timestamp(CONFIG["split_by_target_date"]["validation"][1] + "-01"), "test rows leaked"
folds = expanding_folds(dev.target_date, CONFIG["cv_validation_years"])
y = dev.target_class.astype(int)
print(f"{len(dev)} rows, {dev.target_date.nunique()} target months; fold sizes:",
      [(len(a), len(b)) for a, b in folds])

# %%
FEATURE_SETS = {"with_enso": NUMERIC_FEATURES, "no_enso": [f for f in NUMERIC_FEATURES if f not in ENSO_FEATURES]}
selection = {}
for name, numeric in FEATURE_SETS.items():
    X = dev[numeric + ["province_id"]]
    pipe = models.decision_tree(numeric, PROVINCE_IDS, CONFIG["seed"])
    best, cv = models.tune(pipe, models.DT_GRID, X, y, folds, models.MACRO_F1)
    cv.to_csv(path("reports", "tuning", f"dt_{name}.csv"), index=False)
    by_weight = cv.groupby(cv.param_model__class_weight.astype(str)).mean_test_score.max().to_dict()

    tr, va = (dev.split == "train").to_numpy(), (dev.split == "validation").to_numpy()
    on_train = clone(pipe).set_params(**best).fit(X[tr], y[tr])
    holdout = classification(y[va], on_train.predict(X[va]))
    train_fit = classification(y[tr], on_train.predict(X[tr]))

    final = clone(pipe).set_params(**best).fit(X, y)  # refit on 1981–2020 targets; test untouched
    out = path("models", "decision_tree_classifier.joblib") if name == "with_enso" else \
        path("models", "ablation", "decision_tree_classifier_no_enso.joblib")
    joblib.dump(final, out)
    selection[name] = {
        "features": numeric + ["province_id"], "best_params": {k: v for k, v in best.items()},
        "cv_macro_f1_mean": float(cv.mean_test_score.iloc[0]), "cv_macro_f1_std": float(cv.std_test_score.iloc[0]),
        "best_cv_macro_f1_by_class_weight": by_weight,
        "validation_2016_2020_fit_on_train_only": holdout,
        "train_fit_macro_f1": train_fit["macro_f1"],
        "final_fit_target_months": [dev.target_date.min().strftime("%Y-%m"), dev.target_date.max().strftime("%Y-%m")],
        "final_fit_rows": int(len(dev)), "tree_depth": int(final[-1].get_depth()), "leaves": int(final[-1].get_n_leaves()),
        "artifact": out.name,
    }
    print(name, json.dumps({k: selection[name][k] for k in ("best_params", "cv_macro_f1_mean", "train_fit_macro_f1")}, default=str))
    print("  validation macro-F1 (fit on train only):", round(holdout["macro_f1"], 3), "| by class_weight:", by_weight)

path("models", "selection_decision_tree.json").write_text(json.dumps(selection, indent=2, default=str))

# %% [markdown]
# ## Overfitting check, feature importance and tree

# %%
final = joblib.load(path("models", "decision_tree_classifier.joblib"))
names = final[0].get_feature_names_out()
imp = pd.Series(final[-1].feature_importances_, index=names).sort_values()
imp.to_csv(path("reports", "tuning", "dt_feature_importance.csv"))
fig, ax = plt.subplots(figsize=(7, 5))
imp.plot.barh(ax=ax, color="#2F5D50")
ax.set(title="Decision Tree feature importance (impurity decrease)", xlabel="importance")
fig.savefig(path("reports", "figures", "06_dt_feature_importance.png"), dpi=200, bbox_inches="tight")

fig, ax = plt.subplots(figsize=(22, 10))
plot_tree(final[-1], feature_names=list(names), class_names=["None", "Moderate", "Severe", "Extreme"],
          max_depth=3, filled=True, fontsize=7, ax=ax, impurity=False, proportion=True)
ax.set_title("Decision Tree, top 3 levels")
fig.savefig(path("reports", "figures", "06_dt_tree_top3.png"), dpi=150, bbox_inches="tight")
print(f"train macro-F1 {selection['with_enso']['train_fit_macro_f1']:.3f} vs CV {selection['with_enso']['cv_macro_f1_mean']:.3f}"
      " — a large gap means overfitting.")

# %% [markdown]
# **Interpretation.** Fill in from the printed values: chosen depth and leaf size, train-vs-CV gap,
# whether `class_weight="balanced"` raised CV macro-F1, and which features the tree uses most.
# Impurity-based importance favours features with many split points; treat it as descriptive.
