# %% [markdown]
# # 07 — K-Nearest Neighbors regression (next-month SPI-3)
#
# **Purpose.** Tune and fit `KNeighborsRegressor` to predict `target_spi3`, with and without ENSO features.
# Drought classes are derived from the predicted SPI-3 **after** regression, with the shared thresholds.
# No KNN classifier is trained.
#
# **Preprocessing.** StandardScaler on numeric features and one-hot province, both inside the pipeline so they
# are fitted on training rows only. The grid also tests dropping the province column (`prep__prov = drop`),
# because one-hot columns change distances differently from scaled numeric ones.
#
# **Tuning.** n_neighbors, weights, metric, province encoding; scored by RMSE over the same five
# expanding-window folds as notebook 06. Test months are not used.
#
# **Known limit.** A KNN prediction is an average of training targets, so it cannot go below the lowest or above
# the highest SPI-3 seen in training, and averaging pulls extremes toward the middle.
#
# **Inputs.** `data/processed/tigaman_ml_dataset.csv`. **Outputs.** `models/knn_regressor.joblib`,
# `models/ablation/knn_regressor_no_enso.joblib`, `models/selection_knn.json`, `reports/tuning/knn_*.csv`.

# %% SETUP

# %%
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from src.config import PROVINCE_IDS
from src.drought import classes
from src.evaluation.metrics import classification, regression
from src.features.build import ENSO_FEATURES, NUMERIC_FEATURES
from src.training import models
from src.training.splits import expanding_folds

ds = pd.read_csv(path("data", "processed", "tigaman_ml_dataset.csv"), parse_dates=["date", "target_date"])
dev = ds[ds.usable & ds.split.isin(["train", "validation"])].sort_values(["target_date", "province_id"]).reset_index(drop=True)
assert dev.target_date.max() <= pd.Timestamp(CONFIG["split_by_target_date"]["validation"][1] + "-01"), "test rows leaked"
folds = expanding_folds(dev.target_date, CONFIG["cv_validation_years"])
y = dev.target_spi3.astype(float)

# %%
FEATURE_SETS = {"with_enso": NUMERIC_FEATURES, "no_enso": [f for f in NUMERIC_FEATURES if f not in ENSO_FEATURES]}
selection = {}
for name, numeric in FEATURE_SETS.items():
    X = dev[numeric + ["province_id"]]
    pipe = models.knn(numeric, PROVINCE_IDS)
    best, cv = models.tune(pipe, models.knn_grid(PROVINCE_IDS), X, y, folds, "neg_root_mean_squared_error")
    cv["param_prep__prov"] = cv.param_prep__prov.map(lambda v: "drop" if v == "drop" else "onehot")
    cv.to_csv(path("reports", "tuning", f"knn_{name}.csv"), index=False)
    by_enc = (-cv.groupby("param_prep__prov").mean_test_score.max()).to_dict()

    tr, va = (dev.split == "train").to_numpy(), (dev.split == "validation").to_numpy()
    on_train = clone(pipe).set_params(**best).fit(X[tr], y[tr])
    pv = on_train.predict(X[va])
    holdout = regression(y[va], pv)
    holdout_cls = classification(dev.target_class[va].astype(int), classes.classify(pv).astype(int))

    final = clone(pipe).set_params(**best).fit(X, y)
    out = path("models", "knn_regressor.joblib") if name == "with_enso" else path("models", "ablation", "knn_regressor_no_enso.joblib")
    joblib.dump(final, out)
    selection[name] = {
        "features": numeric + ["province_id"],
        "best_params": {k: ("drop" if v == "drop" else "onehot") if k == "prep__prov" else v for k, v in best.items()},
        "cv_rmse_mean": float(-cv.mean_test_score.iloc[0]), "cv_rmse_std": float(cv.std_test_score.iloc[0]),
        "best_cv_rmse_by_province_encoding": by_enc,
        "validation_2016_2020_fit_on_train_only": holdout,
        "validation_derived_class_macro_f1": holdout_cls["macro_f1"],
        "training_target_range": [float(y.min()), float(y.max())],
        "final_fit_rows": int(len(dev)), "artifact": out.name,
    }
    print(name, selection[name]["best_params"], f"CV RMSE {selection[name]['cv_rmse_mean']:.3f}",
          f"| holdout RMSE {holdout['rmse']:.3f} | by encoding {by_enc}")

path("models", "selection_knn.json").write_text(json.dumps(selection, indent=2, default=str))

# %% [markdown]
# **Interpretation.** Fill in from the printed values: chosen k, weighting and metric; whether one-hot province
# helped; the training target range (the model cannot predict outside it).
