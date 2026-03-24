"""
model.py
========
Trains an XGBoost (default) classifier to predict BUY / HOLD / SELL signals.
Saves model.pkl and a feature-importance CSV.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from typing import Tuple, Dict, Any

from sklearn.model_selection import TimeSeriesSplit
from sklearn.preprocessing   import LabelEncoder
from sklearn.metrics         import (accuracy_score, precision_score,
                                     recall_score, f1_score,
                                     confusion_matrix, classification_report)
from xgboost import XGBClassifier
from loguru  import logger


LABEL_MAP    = {0: "SELL", 1: "HOLD", 2: "BUY"}
MODEL_PATH   = os.path.join(os.path.dirname(__file__), "..", "models", "model.pkl")
METRICS_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "metrics.json")
IMPORTANCE_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "feature_importance.csv")

os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)


# ── Training ──────────────────────────────────────────────────────────────────

def train(X: pd.DataFrame, y: pd.Series,
          n_splits: int = 5) -> Tuple[XGBClassifier, Dict[str, Any]]:
    """
    Walk-forward cross-validation on time-series data.
    Fits a final model on the full dataset and returns it with metrics.
    """
    tscv    = TimeSeriesSplit(n_splits=n_splits)
    scores  = []

    model = XGBClassifier(
        n_estimators       = 400,
        max_depth          = 6,
        learning_rate      = 0.05,
        subsample          = 0.8,
        colsample_bytree   = 0.8,
        use_label_encoder  = False,
        eval_metric        = "mlogloss",
        random_state       = 42,
        n_jobs             = -1,
    )

    X_arr = X.values.astype(np.float32)
    y_arr = y.values.astype(int)

    for fold, (train_idx, val_idx) in enumerate(tscv.split(X_arr)):
        X_tr, X_val = X_arr[train_idx], X_arr[val_idx]
        y_tr, y_val = y_arr[train_idx], y_arr[val_idx]

        m = XGBClassifier(
            n_estimators     = 400,
            max_depth        = 6,
            learning_rate    = 0.05,
            subsample        = 0.8,
            colsample_bytree = 0.8,
            eval_metric      = "mlogloss",
            random_state     = 42,
            n_jobs           = -1,
        )
        m.fit(X_tr, y_tr,
              eval_set=[(X_val, y_val)],
              verbose=False)

        preds  = m.predict(X_val)
        acc    = accuracy_score(y_val, preds)
        scores.append(acc)
        logger.info(f"  Fold {fold+1}/{n_splits} – accuracy: {acc:.4f}")

    logger.info(f"CV accuracy: {np.mean(scores):.4f} ± {np.std(scores):.4f}")

    # Final fit on full data
    model.fit(X_arr, y_arr, verbose=False)

    # Evaluate on last 20 % (out-of-time)
    split     = int(len(X_arr) * 0.8)
    y_pred    = model.predict(X_arr[split:])
    y_true    = y_arr[split:]
    metrics   = _compute_metrics(y_true, y_pred)
    metrics["cv_accuracy_mean"] = float(np.mean(scores))
    metrics["cv_accuracy_std"]  = float(np.std(scores))

    logger.info("\n" + classification_report(y_true, y_pred,
                                             target_names=["SELL","HOLD","BUY"]))
    return model, metrics


def _compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, Any]:
    return {
        "accuracy" : float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, average="weighted",
                                           zero_division=0)),
        "recall"   : float(recall_score   (y_true, y_pred, average="weighted",
                                           zero_division=0)),
        "f1"       : float(f1_score       (y_true, y_pred, average="weighted",
                                           zero_division=0)),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }


# ── Persist / load ────────────────────────────────────────────────────────────

def save_model(model: XGBClassifier, feature_names: list,
               metrics: Dict[str, Any]) -> None:
    payload = {"model": model, "feature_names": feature_names}
    joblib.dump(payload, MODEL_PATH)
    logger.success(f"Model saved → {MODEL_PATH}")

    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)
    logger.success(f"Metrics saved → {METRICS_PATH}")

    imp_df = pd.DataFrame({
        "feature"   : feature_names,
        "importance": model.feature_importances_,
    }).sort_values("importance", ascending=False)
    imp_df.to_csv(IMPORTANCE_PATH, index=False)
    logger.success(f"Feature importance → {IMPORTANCE_PATH}")


def load_model() -> Tuple[XGBClassifier, list]:
    payload       = joblib.load(MODEL_PATH)
    model         = payload["model"]
    feature_names = payload["feature_names"]
    logger.info(f"Model loaded ← {MODEL_PATH}")
    return model, feature_names
