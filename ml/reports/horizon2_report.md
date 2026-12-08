# Two-months-ahead models (h=2)

Final fit: 2850 rows, target months 1981-06..2020-12. Test: 360 rows, 2021-2025.
Same features, grids and expanding folds (2016-2020) as the 1-month models; only the target is one month later.

## Chosen hyperparameters

- Decision Tree: `{'model__class_weight': None, 'model__criterion': 'entropy', 'model__max_depth': None, 'model__min_samples_leaf': 1, 'model__min_samples_split': 10}` (CV macro-F1 0.279)
- KNN: `{'model__metric': 'manhattan', 'model__n_neighbors': 15, 'model__weights': 'uniform', 'prep__prov': 'drop'}` (CV RMSE 0.693)

## Test 2021-2025

| Metric | DT h=2 | KNN h=2 | Persistence h=2 | DT h=1 | KNN h=1 |
|---|---|---|---|---|---|
| Drought rows | 14 | | | | |
| Drought recall | 86% | 64% | 29% | 79% | n/a |
| False alarms | 12% | 5% | 3% | | |
| Macro-F1 | 0.259 | 0.357 | 0.300 | 0.407 | |
| KNN RMSE | | 0.668 | 0.806 | | nan |

## El Niño holdouts (h=2 hyperparameters fixed)

| Event | Drought rows | DT recall | KNN recall | Persist. recall | DT severe | KNN severe | Persist. severe |
|---|---|---|---|---|---|---|---|
| 1982-83 | 58 | 67% | 69% | 76% | 44% | 33% | 73% |
| 1987-88 | 14 | 50% | 43% | 43% | 67% | 0% | 67% |
| 1991-92 | 43 | 56% | 33% | 60% | 46% | 12% | 33% |
| 1997-98 | 53 | 64% | 64% | 77% | 44% | 28% | 62% |
| 2009-10 | 6 | 0% | 0% | 0% | 0% | 0% | 0% |
| 2015-16 | 41 | 66% | 66% | 66% | 24% | 24% | 29% |

Few drought rows: differences of a few points are noise. No significance test was run.
