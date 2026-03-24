"""
train_model.py
==============
Builds the ML feature matrix from all tickers, trains XGBoost, saves model.
"""

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd
import numpy  as np
from loguru import logger
from tqdm   import tqdm

from backend.features       import build_feature_matrix
from backend.pattern_mining import load_patterns
from backend.model          import train, save_model

RAW_DIR     = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PATTERN_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "patterns")
GLOBAL_PATS = os.path.join(PATTERN_DIR, "global_patterns.json")


def main():
    if not os.path.exists(GLOBAL_PATS):
        logger.error("Global patterns not found. Run mine_patterns.py first.")
        return

    patterns = load_patterns(GLOBAL_PATS)
    logger.info(f"Using {len(patterns)} global patterns as features.")

    X_parts, y_parts = [], []

    csv_files = [f for f in os.listdir(RAW_DIR) if f.endswith(".csv")]
    for fname in tqdm(csv_files, desc="Building features"):
        ticker = fname.replace(".csv", "")
        df     = pd.read_csv(os.path.join(RAW_DIR, fname),
                             index_col="Datetime", parse_dates=True)
        df.sort_index(inplace=True)

        try:
            X, y = build_feature_matrix(df, patterns)
            X_parts.append(X)
            y_parts.append(y)
        except Exception as e:
            logger.warning(f"[{ticker}] feature build failed: {e}")

    if not X_parts:
        logger.error("No feature data. Cannot train.")
        return

    X_all = pd.concat(X_parts, ignore_index=True)
    y_all = pd.concat(y_parts, ignore_index=True)

    logger.info(f"Training on {len(X_all):,} samples, {X_all.shape[1]} features.")
    logger.info(f"Label distribution: {y_all.value_counts().to_dict()}")

    model, metrics = train(X_all, y_all)
    save_model(model, list(X_all.columns), metrics)

    logger.success("Training complete.")
    logger.info(f"  Accuracy : {metrics['accuracy']:.4f}")
    logger.info(f"  F1 Score : {metrics['f1']:.4f}")


if __name__ == "__main__":
    main()
