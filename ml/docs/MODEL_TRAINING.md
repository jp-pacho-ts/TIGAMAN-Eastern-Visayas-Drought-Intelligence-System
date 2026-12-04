# Model training

Two independent models; they are never combined into one prediction.

| | Decision Tree | K-Nearest Neighbors |
|---|---|---|
| Task | classification of `target_class` | regression of `target_spi3` |
| Estimator | `DecisionTreeClassifier(random_state=42)` | `KNeighborsRegressor` |
| Preprocessing (inside the Pipeline) | one-hot `province_id`; numeric passthrough (trees do not need scaling) | `StandardScaler` on numeric; province one-hot **or dropped** (tuned) |
| Grid | criterion {gini, entropy}; max_depth {3, 5, 7, 10, None}; min_samples_split {2, 5, 10}; min_samples_leaf {1, 5, 10}; class_weight {None, balanced} | n_neighbors {3, 5, 7, 9, 11, 15}; weights {uniform, distance}; metric {euclidean, manhattan}; province {one-hot, drop} |
| Selection metric | macro-F1 | RMSE |
| Classes | predicted directly | derived from predicted SPI-3 with the shared thresholds, after regression |

## Chronological design (by target month)

| partition | target months | role |
|---|---|---|
| training | 1981 – 2015 | fitting |
| validation | 2016 – 2020 | model selection |
| test | 2021 – 2025 | scored once, in notebook 08 |

The proposed 1991 start was moved to 1981 (approved 2026-11-30) to lengthen the training record and to match the
SPI calibration period. The first usable target month is about May 1981, after the 3-month SPI window and one lag.

**Cross-validation.** Five expanding-window folds: fold *k* trains on all target months before year *y_k* and
validates on *y_k* ∈ {2016, …, 2020}. Folds split whole target months, so all six provinces of a month stay
together and no fold trains on its own future. Hyperparameters with the best mean fold score are chosen
(Bergmeir & Benítez, 2012, discuss time-series validation). As a second view, each chosen model is also fitted on
1981–2015 only and scored on 2016–2020; this is reported, not used for selection.

**Final fit.** The chosen pipelines are refitted on all training and validation rows (targets 1981–2020) and saved.
Test rows are excluded by an assertion in notebooks 06 and 07.

**Imbalance.** No oversampling (it would mix time periods). The Decision Tree grid includes
`class_weight="balanced"`; the notebook reports the best CV score with and without it.

**ENSO ablation.** Every step is repeated without `oni` and `oni_lag1`. Same folds, same grids.

## References

- Pedregosa, F. et al. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*
  12, 2825–2830.
- Bergmeir, C., & Benítez, J. M. (2012). On the use of cross-validation for time series predictor evaluation.
  *Information Sciences* 191, 192–213.
