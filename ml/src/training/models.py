"""Pipelines, search grids and chronological tuning for the Decision Tree and KNN models."""

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.metrics import f1_score, make_scorer
from sklearn.model_selection import GridSearchCV
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from src.drought.classes import CLASS_IDS


def _onehot(provinces: list[str]) -> OneHotEncoder:
    # Fixed categories so every fold encodes the same columns; unknown provinces raise instead of mapping to zeros.
    return OneHotEncoder(categories=[provinces], handle_unknown="error", sparse_output=False)


def decision_tree(numeric: list[str], provinces: list[str], seed: int) -> Pipeline:
    """Trees split on raw values, so numeric features are passed through unscaled."""
    prep = ColumnTransformer([("prov", _onehot(provinces), ["province_id"]), ("num", "passthrough", numeric)])
    return Pipeline([("prep", prep), ("model", DecisionTreeClassifier(random_state=seed))])


def knn(numeric: list[str], provinces: list[str]) -> Pipeline:
    """Distances need comparable scales: StandardScaler is fitted inside the pipeline on training rows only."""
    prep = ColumnTransformer([("prov", _onehot(provinces), ["province_id"]), ("num", StandardScaler(), numeric)])
    return Pipeline([("prep", prep), ("model", KNeighborsRegressor())])


DT_GRID = {
    "model__criterion": ["gini", "entropy"],
    "model__max_depth": [3, 5, 7, 10, None],
    "model__min_samples_split": [2, 5, 10],
    "model__min_samples_leaf": [1, 5, 10],
    "model__class_weight": [None, "balanced"],
}


def knn_grid(provinces: list[str]) -> dict:
    # prep__prov tests the effect of province encoding on the distance: one-hot vs. no province column.
    return {
        "model__n_neighbors": [3, 5, 7, 9, 11, 15],
        "model__weights": ["uniform", "distance"],
        "model__metric": ["euclidean", "manhattan"],
        "prep__prov": [_onehot(provinces), "drop"],
    }


MACRO_F1 = make_scorer(f1_score, average="macro", labels=CLASS_IDS, zero_division=0)


def tune(pipe: Pipeline, grid: dict, X: pd.DataFrame, y: pd.Series, folds, scoring) -> tuple[dict, pd.DataFrame]:
    """Exhaustive search over chronological folds. refit=False: the final fit is an explicit, recorded step."""
    gs = GridSearchCV(pipe, grid, scoring=scoring, cv=folds, refit=False, n_jobs=-1, error_score="raise")
    gs.fit(X, y)
    res = pd.DataFrame(gs.cv_results_).sort_values("rank_test_score")
    return gs.best_params_, res
