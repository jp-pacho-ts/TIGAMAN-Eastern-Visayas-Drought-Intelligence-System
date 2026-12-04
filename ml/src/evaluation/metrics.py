"""Classification and regression metrics. Nothing here is hard-coded; every number comes from y_true / y_pred."""

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, mean_absolute_error, mean_squared_error,
    precision_recall_fscore_support, r2_score,
)

from src.drought.classes import CLASS_IDS, LABELS


def classification(y_true, y_pred) -> dict:
    y_true, y_pred = np.asarray(y_true, dtype=int), np.asarray(y_pred, dtype=int)
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=CLASS_IDS, zero_division=0)
    return {
        "n": int(len(y_true)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_precision": float(p.mean()),
        "macro_recall": float(r.mean()),
        "macro_f1": float(f1_score(y_true, y_pred, labels=CLASS_IDS, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, labels=CLASS_IDS, average="weighted", zero_division=0)),
        "per_class": {
            LABELS[c]: {"precision": float(p[i]), "recall": float(r[i]), "f1": float(f[i]), "support": int(s[i])}
            for i, c in enumerate(CLASS_IDS)
        },
        "drought_recall": float(np.mean(y_pred[y_true >= 1] >= 1)) if (y_true >= 1).any() else None,
        "confusion_matrix": {"labels": [LABELS[c] for c in CLASS_IDS],
                             "matrix": confusion_matrix(y_true, y_pred, labels=CLASS_IDS).tolist()},
    }


def regression(y_true, y_pred) -> dict:
    y_true, y_pred = np.asarray(y_true, dtype=float), np.asarray(y_pred, dtype=float)
    mse = mean_squared_error(y_true, y_pred)
    return {"n": int(len(y_true)), "mae": float(mean_absolute_error(y_true, y_pred)), "mse": float(mse),
            "rmse": float(np.sqrt(mse)), "r2": float(r2_score(y_true, y_pred))}


def regression_by(df: pd.DataFrame, by: str, true_col: str, pred_col: str) -> pd.DataFrame:
    return pd.DataFrame({k: regression(g[true_col], g[pred_col]) for k, g in df.groupby(by)}).T
