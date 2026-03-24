"""
features.py
===========
Converts raw OHLCV data into:
  1. Discrete state sequences  (UP / FLAT / DOWN)
  2. Technical-indicator sequences (RSI zones, MACD signal, MA-cross)
  3. ML feature vectors per time-window (pattern flags + numeric indicators)
"""

import os
import numpy as np
import pandas as pd
from typing import List, Tuple, Dict
from loguru import logger

# ── Thresholds ───────────────────────────────────────────────────────────────
PRICE_UP_THRESH   =  0.002   # >+0.2 % → UP
PRICE_DOWN_THRESH = -0.002   # <-0.2 % → DOWN
RSI_PERIOD        = 14
FAST_MA           = 10
SLOW_MA           = 30
MACD_FAST         = 12
MACD_SLOW         = 26
MACD_SIGNAL       = 9
WINDOW_SIZE       = 20       # bars per feature window
FUTURE_BARS       = 8        # ~2 hours ahead for label


# ── Sequence encoding ─────────────────────────────────────────────────────────

def encode_price_states(close: pd.Series) -> List[int]:
    """
    Convert a Close price series to a list of integer states:
      UP=1, FLAT=0, DOWN=-1
    based on percentage returns between consecutive bars.
    """
    pct = close.pct_change().fillna(0)
    states = []
    for r in pct:
        if r > PRICE_UP_THRESH:
            states.append(1)
        elif r < PRICE_DOWN_THRESH:
            states.append(-1)
        else:
            states.append(0)
    return states


def encode_rsi_states(close: pd.Series) -> List[int]:
    """
    RSI-based discrete states:
      OVERSOLD(2)  → RSI < 30
      NEUTRAL(0)   → 30 ≤ RSI ≤ 70
      OVERBOUGHT(3)→ RSI > 70
    """
    delta = close.diff()
    gain  = delta.clip(lower=0)
    loss  = (-delta).clip(lower=0)
    avg_g = gain.ewm(alpha=1/RSI_PERIOD, min_periods=RSI_PERIOD).mean()
    avg_l = loss.ewm(alpha=1/RSI_PERIOD, min_periods=RSI_PERIOD).mean()
    rs    = avg_g / (avg_l + 1e-9)
    rsi   = 100 - 100 / (1 + rs)

    states = []
    for v in rsi.fillna(50):
        if v < 30:
            states.append(2)    # oversold
        elif v > 70:
            states.append(3)    # overbought
        else:
            states.append(0)    # neutral
    return states


def encode_macd_states(close: pd.Series) -> List[int]:
    """
    MACD histogram sign:
      POSITIVE(1), NEGATIVE(-1)
    """
    ema_fast   = close.ewm(span=MACD_FAST, adjust=False).mean()
    ema_slow   = close.ewm(span=MACD_SLOW, adjust=False).mean()
    macd_line  = ema_fast - ema_slow
    signal_line= macd_line.ewm(span=MACD_SIGNAL, adjust=False).mean()
    histogram  = macd_line - signal_line
    return [1 if v >= 0 else -1 for v in histogram.fillna(0)]


# ── Technical indicators as numeric features ──────────────────────────────────

def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add RSI, MACD, Bollinger Bands, ATR, momentum to an OHLCV DataFrame.
    Returns df with extra columns.
    """
    close = df["Close"]
    high  = df["High"]
    low   = df["Low"]

    # RSI
    delta = close.diff()
    gain  = delta.clip(lower=0)
    loss  = (-delta).clip(lower=0)
    avg_g = gain.ewm(alpha=1/RSI_PERIOD, min_periods=RSI_PERIOD).mean()
    avg_l = loss.ewm(alpha=1/RSI_PERIOD, min_periods=RSI_PERIOD).mean()
    df["rsi"] = 100 - 100 / (1 + avg_g / (avg_l + 1e-9))

    # Moving averages
    df["ma_fast"]  = close.rolling(FAST_MA).mean()
    df["ma_slow"]  = close.rolling(SLOW_MA).mean()
    df["ma_cross"] = (df["ma_fast"] - df["ma_slow"]) / close   # normalised cross

    # MACD
    ema_f = close.ewm(span=MACD_FAST,   adjust=False).mean()
    ema_s = close.ewm(span=MACD_SLOW,   adjust=False).mean()
    macd  = ema_f - ema_s
    sig   = macd.ewm(span=MACD_SIGNAL,  adjust=False).mean()
    df["macd_hist"] = (macd - sig) / (close + 1e-9)

    # Bollinger Bands (20-bar)
    sma20 = close.rolling(20).mean()
    std20 = close.rolling(20).std()
    df["bb_upper"] = (sma20 + 2 * std20 - close) / (close + 1e-9)
    df["bb_lower"] = (close - (sma20 - 2 * std20)) / (close + 1e-9)

    # ATR (14-bar)
    hl   = high - low
    hc   = (high - close.shift()).abs()
    lc   = (low  - close.shift()).abs()
    tr   = pd.concat([hl, hc, lc], axis=1).max(axis=1)
    df["atr_pct"] = tr.rolling(14).mean() / (close + 1e-9)

    # Momentum (10-bar return)
    df["momentum"] = close.pct_change(10)

    # Volume z-score
    vol_mean = df["Volume"].rolling(20).mean()
    vol_std  = df["Volume"].rolling(20).std() + 1e-9
    df["vol_zscore"] = (df["Volume"] - vol_mean) / vol_std

    return df


# ── Label generation ──────────────────────────────────────────────────────────

def generate_labels(close: pd.Series, future_bars: int = FUTURE_BARS,
                    buy_thresh: float = 0.01, sell_thresh: float = -0.01) -> pd.Series:
    """
    Forward-looking return label:
      BUY (2)  → future return > +1%
      SELL (0) → future return < -1%
      HOLD (1) → otherwise
    """
    future_return = close.shift(-future_bars) / close - 1
    labels = np.where(future_return > buy_thresh,  2,
             np.where(future_return < sell_thresh, 0, 1))
    return pd.Series(labels, index=close.index, name="label")


# ── Pattern feature encoding ──────────────────────────────────────────────────

def patterns_to_features(sequences: List[List[int]],
                          patterns: List[List[int]],
                          window: int = WINDOW_SIZE) -> np.ndarray:
    """
    For each position i, look back `window` bars.
    Check which discovered patterns appear in that window.
    Returns binary feature matrix of shape (N, len(patterns)).
    """
    n = len(sequences)
    feat = np.zeros((n, len(patterns)), dtype=np.float32)

    for i in range(window, n):
        window_seq = sequences[i - window: i]
        for j, pat in enumerate(patterns):
            feat[i, j] = float(_subsequence_match(window_seq, pat))

    return feat


def _subsequence_match(sequence: List[int], pattern: List[int]) -> bool:
    """Check if `pattern` appears as a (not-necessarily contiguous) subsequence."""
    it = iter(sequence)
    return all(elem in it for elem in pattern)


# ── Full feature-matrix builder ───────────────────────────────────────────────

def build_feature_matrix(df: pd.DataFrame,
                          patterns: List[List[int]]) -> Tuple[pd.DataFrame, pd.Series]:
    """
    Given an OHLCV DataFrame and a list of mined patterns, produce:
      X : feature DataFrame (indicators + pattern flags)
      y : label Series
    """
    df = df.copy()
    df = compute_indicators(df)
    y  = generate_labels(df["Close"])

    # Price-state sequences for pattern matching
    states = encode_price_states(df["Close"])

    # Pattern features
    pat_feats = patterns_to_features(states, patterns, window=WINDOW_SIZE)
    pat_cols  = [f"pattern_{i}" for i in range(len(patterns))]
    pat_df    = pd.DataFrame(pat_feats, index=df.index, columns=pat_cols)

    # Numeric indicator features
    num_cols = ["rsi", "ma_cross", "macd_hist", "bb_upper", "bb_lower",
                "atr_pct", "momentum", "vol_zscore"]
    X = pd.concat([df[num_cols], pat_df], axis=1)
    X = X.replace([np.inf, -np.inf], np.nan).fillna(0)

    # Drop rows where label is NaN (end of series)
    valid = y.notna()
    return X[valid], y[valid]


# ── Sequence export helper ────────────────────────────────────────────────────

def export_sequences(ticker: str, df: pd.DataFrame, out_dir: str) -> None:
    """Save price-state and RSI-state sequences to CSV for Seq2Pat."""
    os.makedirs(out_dir, exist_ok=True)
    price_states = encode_price_states(df["Close"])
    rsi_states   = encode_rsi_states(df["Close"])
    macd_states  = encode_macd_states(df["Close"])

    seq_df = pd.DataFrame({
        "Datetime"   : df.index,
        "price_state": price_states,
        "rsi_state"  : rsi_states,
        "macd_state" : macd_states,
    })
    path = os.path.join(out_dir, f"{ticker}_sequences.csv")
    seq_df.to_csv(path, index=False)
    logger.info(f"[{ticker}] Sequences saved → {path}")
