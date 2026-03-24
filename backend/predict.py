"""
predict.py
==========
Prediction pipeline:
  1. Load latest OHLCV data for a ticker (from CSV or live yfinance fetch)
  2. Compute indicators & encode sequences
  3. Match against stored patterns
  4. Build feature vector
  5. Load model & return BUY / HOLD / SELL signal with confidence
"""

import os
import json
import numpy as np
import pandas as pd
import yfinance as yf
from typing import Dict, Any, List
from loguru import logger

from .features      import compute_indicators, encode_price_states, \
                           patterns_to_features, generate_labels, WINDOW_SIZE
from .pattern_mining import load_patterns
from .model         import load_model, LABEL_MAP

RAW_DIR      = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PATTERN_DIR  = os.path.join(os.path.dirname(__file__), "..", "data", "patterns")
GLOBAL_PATS  = os.path.join(PATTERN_DIR, "global_patterns.json")


def _load_df(ticker: str, use_live: bool = False) -> pd.DataFrame:
    """Load data from CSV or fetch live from yfinance."""
    if use_live:
        df = yf.download(ticker, period="60d", interval="15m",
                         auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [c[0] for c in df.columns]
    else:
        path = os.path.join(RAW_DIR, f"{ticker}.csv")
        if not os.path.exists(path):
            raise FileNotFoundError(f"No CSV for {ticker}. Run fetch_data.py first.")
        df = pd.read_csv(path, index_col="Datetime", parse_dates=True)
    df.sort_index(inplace=True)
    return df


def predict_signal(ticker: str, use_live: bool = False) -> Dict[str, Any]:
    """
    Main prediction function.
    Returns dict with signal, confidence, top features, etc.
    """
    # Load data
    df = _load_df(ticker, use_live=use_live)
    df = compute_indicators(df)

    # Load patterns and model
    pat_path = os.path.join(PATTERN_DIR, f"{ticker}_patterns.json")
    if not os.path.exists(pat_path):
        pat_path = GLOBAL_PATS   # fall back to global patterns
    patterns = load_patterns(pat_path) if os.path.exists(pat_path) else []

    model, feature_names = load_model()

    # Build feature vector for the LAST bar
    states    = encode_price_states(df["Close"])
    pat_feats = patterns_to_features(states, patterns, window=WINDOW_SIZE)
    pat_cols  = [f"pattern_{i}" for i in range(len(patterns))]

    num_cols = ["rsi", "ma_cross", "macd_hist", "bb_upper", "bb_lower",
                "atr_pct", "momentum", "vol_zscore"]
    df_feat  = pd.concat([
        df[num_cols].replace([np.inf, -np.inf], np.nan).fillna(0),
        pd.DataFrame(pat_feats, index=df.index, columns=pat_cols),
    ], axis=1)

    # Align feature columns to training schema
    for col in feature_names:
        if col not in df_feat.columns:
            df_feat[col] = 0.0
    df_feat = df_feat[feature_names]

    last_row = df_feat.iloc[[-1]].values.astype(np.float32)

    # Predict
    proba     = model.predict_proba(last_row)[0]
    pred_idx  = int(np.argmax(proba))
    signal    = LABEL_MAP[pred_idx]
    confidence= float(proba[pred_idx])

    # Detected patterns at the tail
    detected = []
    for i, pat in enumerate(patterns):
        if pat_feats[-1, i] == 1.0:
            detected.append(pat)

    # Recent price info
    latest_close = float(df["Close"].iloc[-1])
    rsi_val      = float(df["rsi"].iloc[-1]) if "rsi" in df.columns else None

    return {
        "ticker"     : ticker,
        "signal"     : signal,
        "confidence" : round(confidence, 4),
        "probabilities": {
            "SELL": round(float(proba[0]), 4),
            "HOLD": round(float(proba[1]), 4),
            "BUY" : round(float(proba[2]), 4),
        },
        "latest_close"   : round(latest_close, 2),
        "rsi"            : round(rsi_val, 2) if rsi_val else None,
        "detected_patterns": detected[:10],   # top 10 for brevity
        "timestamp"      : str(df.index[-1]),
    }


def get_history(ticker: str, bars: int = 100) -> List[Dict]:
    """Return recent price bars for charting."""
    df = _load_df(ticker)
    tail = df.tail(bars).copy()
    tail = compute_indicators(tail)

    # Reset index to make Datetime a column
    tail = tail.reset_index()

    records = []
    for _, row in tail.iterrows():
        records.append({
            "datetime": str(row["Datetime"]),
            "open"    : round(float(row["Open"]),   2),
            "high"    : round(float(row["High"]),   2),
            "low"     : round(float(row["Low"]),    2),
            "close"   : round(float(row["Close"]),  2),
            "volume"  : int(row["Volume"]),
            "rsi"     : round(float(row["rsi"]), 2) if "rsi" in row and not pd.isna(row["rsi"]) else 0,
        })
    return records


def get_patterns(ticker: str) -> List[List[int]]:
    """Return the mined patterns for a ticker."""
    pat_path = os.path.join(PATTERN_DIR, f"{ticker}_patterns.json")
    if not os.path.exists(pat_path):
        pat_path = GLOBAL_PATS
    if not os.path.exists(pat_path):
        return []
    return load_patterns(pat_path)
