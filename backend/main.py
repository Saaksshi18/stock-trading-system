"""
main.py
=======
FastAPI backend for the Stock Pattern Trading Signal System.

Run with:
    uvicorn backend.main:app --reload --port 8000
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Any, Dict
from loguru import logger
import os, json

from .predict       import predict_signal, get_history, get_patterns

app = FastAPI(
    title       ="Stock Pattern Trading API",
    description ="BUY / HOLD / SELL signals via sequential pattern mining + XGBoost",
    version     ="1.0.0",
)

# Allow all origins in dev (restrict in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins     = ["*"],
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)

TICKERS = [
    "AAPL","MSFT","GOOGL","AMZN","NVDA",
    "META","TSLA","JPM","V","JNJ",
    "UNH","XOM","WMT","PG","MA",
    "HD","BAC","PFE","KO","NFLX",
]


@app.get("/")
def root():
    return {"message": "Stock Pattern Trading API", "version": "1.0.0"}


@app.get("/stocks", response_model=List[str])
def list_stocks():
    """Return all available stock tickers."""
    return TICKERS


@app.get("/predict/{ticker}")
def predict(ticker: str, live: bool = False):
    """
    Return trading signal (BUY / HOLD / SELL) for a given ticker.
    Set ?live=true to fetch fresh data from yfinance.
    """
    ticker = ticker.upper()
    if ticker not in TICKERS:
        raise HTTPException(status_code=404, detail=f"Ticker {ticker} not supported.")
    try:
        result = predict_signal(ticker, use_live=live)
        return result
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Prediction error for {ticker}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/patterns/{ticker}")
def patterns(ticker: str):
    """Return the mined sequential patterns for a ticker."""
    ticker = ticker.upper()
    pats   = get_patterns(ticker)
    return {"ticker": ticker, "patterns": pats, "count": len(pats)}


@app.get("/history/{ticker}")
def history(ticker: str, bars: int = 100):
    """Return the last `bars` OHLCV bars for a ticker."""
    ticker = ticker.upper()
    if ticker not in TICKERS:
        raise HTTPException(status_code=404, detail=f"Ticker {ticker} not supported.")
    try:
        data = get_history(ticker, bars=bars)
        return {"ticker": ticker, "bars": data}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/metrics")
def metrics():
    """Return the trained model evaluation metrics."""
    path = os.path.join(os.path.dirname(__file__), "..", "models", "metrics.json")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Model not trained yet.")
    with open(path) as f:
        return json.load(f)


@app.get("/importance")
def feature_importance():
    """Return feature importance from the trained model."""
    import pandas as pd
    path = os.path.join(os.path.dirname(__file__), "..", "models", "feature_importance.csv")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Model not trained yet.")
    df = pd.read_csv(path)
    return df.head(20).to_dict(orient="records")

@app.get("/projection/{ticker}")
def projection(ticker: str, horizon: int = 4):
    """
    Seq2Pat-powered price projection.
    Uses the currently active Seq2Pat patterns to find historical
    windows with identical pattern signatures, then projects
    the average outcome of those windows forward.
    """
    import numpy as np
    import pandas as pd
    import json

    ticker = ticker.upper()
    if ticker not in TICKERS:
        raise HTTPException(
            status_code=404,
            detail=f"Ticker {ticker} not supported."
        )

    try:
        # ── Load raw price data ───────────────────────────────────────
        raw_path = os.path.join(
            os.path.dirname(__file__), "..", "data", "raw", f"{ticker}.csv"
        )
        df = pd.read_csv(raw_path, index_col="Datetime", parse_dates=True)
        df.sort_index(inplace=True)
        close = df["Close"].values.astype(float)
        n     = len(close)

        WINDOW = 20
        if n < WINDOW + horizon + 10:
            raise HTTPException(status_code=400, detail="Not enough data.")

        # ── Load Seq2Pat patterns ─────────────────────────────────────
        pat_path = os.path.join(
            os.path.dirname(__file__), "..", "data", "patterns",
            f"{ticker}_patterns.json"
        )
        global_path = os.path.join(
            os.path.dirname(__file__), "..", "data", "patterns",
            "global_patterns.json"
        )
        if os.path.exists(pat_path):
            with open(pat_path) as f:
                patterns = json.load(f)
        elif os.path.exists(global_path):
            with open(global_path) as f:
                patterns = json.load(f)
        else:
            patterns = []

        # ── Encode full price series as UP/FLAT/DOWN states ───────────
        def encode_states(prices, up_thresh=0.002, dn_thresh=-0.002):
            states = [0]   # first bar = FLAT
            for i in range(1, len(prices)):
                r = (prices[i] - prices[i-1]) / (prices[i-1] + 1e-9)
                if   r >  up_thresh: states.append(1)
                elif r < dn_thresh:  states.append(-1)
                else:                states.append(0)
            return states

        all_states = encode_states(close)

        # ── Subsequence match helper ──────────────────────────────────
        def has_pattern(window_states, pattern):
            it = iter(window_states)
            return all(elem in it for elem in pattern)

        # ── Get active patterns in the CURRENT last-20-bar window ────
        current_window_states = all_states[n - WINDOW : n]
        active_patterns = []
        active_indices  = []

        for idx, pat in enumerate(patterns):
            if has_pattern(current_window_states, pat):
                active_patterns.append(pat)
                active_indices.append(idx)

        # ── Score every historical window by pattern overlap ──────────
        # For each past window, count how many of the current active
        # patterns it also contains — more overlap = better match
        scores = []
        for i in range(WINDOW, n - horizon - 1):
            hist_states = all_states[i - WINDOW : i]

            # Count how many active patterns this window shares
            overlap = sum(
                1 for pat in active_patterns
                if has_pattern(hist_states, pat)
            )
            if overlap == 0:
                continue

            # Also compute shape similarity as tiebreaker
            cur_norm  = close[n-WINDOW:n] / close[n-WINDOW]
            hist_norm = close[i-WINDOW:i] / close[i-WINDOW]
            shape_sim = 1.0 / (1.0 + float(
                np.sqrt(np.sum((cur_norm - hist_norm)**2))
            ))

            # Combined score: pattern overlap (primary) + shape (secondary)
            combined  = overlap * 10 + shape_sim
            scores.append((combined, overlap, i))

        if not scores:
            # Fallback to pure shape matching if no pattern overlap found
            for i in range(WINDOW, n - horizon - 1):
                cur_norm  = close[n-WINDOW:n] / close[n-WINDOW]
                hist_norm = close[i-WINDOW:i] / close[i-WINDOW]
                dist      = float(np.sqrt(np.sum((cur_norm - hist_norm)**2)))
                scores.append((1/(1+dist)*10, 0, i))

        scores.sort(key=lambda x: x[0], reverse=True)
        top3 = scores[:3]

        # ── Build projection from top-3 historical outcomes ───────────
        matches = []
        for score, overlap, idx in top3:

            # State sequence of this historical match window
            hist_states  = all_states[idx - WINDOW : idx]
            future_prices= close[idx : idx + horizon]
            base         = close[idx - 1]
            future_pct   = [(p/base - 1)*100 for p in future_prices]

            # Which active patterns were in this match?
            shared_pats = [
                pat for pat in active_patterns
                if has_pattern(hist_states, pat)
            ]

            # State labels for display
            state_label = {1:"UP", 0:"FLAT", -1:"DOWN"}
            shared_readable = [
                " → ".join(state_label.get(s,"?") for s in p)
                for p in shared_pats[:4]
            ]

            last_pct = future_pct[-1] if future_pct else 0
            matches.append({
                "similarity"      : round(min(overlap / max(len(active_patterns),1) * 100, 99.9), 1),
                "pattern_overlap" : overlap,
                "match_time"      : str(df.index[idx - WINDOW]),
                "future_pct"      : [round(p,3) for p in future_pct],
                "outcome"         : "BUY"  if last_pct >  0.5 else
                                    "SELL" if last_pct < -0.5 else "HOLD",
                "shared_patterns" : shared_readable,
            })

        # ── Consensus = weighted average of top-3 outcomes ───────────
        import statistics
        consensus = []
        for bar in range(horizon):
            vals = [m["future_pct"][bar] for m in matches
                    if bar < len(m["future_pct"])]
            consensus.append(round(statistics.mean(vals), 3) if vals else 0)

        # ── Recent price history for the chart ────────────────────────
        history = []
        for j in range(max(0, n-40), n):
            history.append({
                "time" : str(df.index[j]),
                "price": round(float(close[j]), 2),
            })

        # ── Active pattern labels for display ─────────────────────────
        state_label    = {1:"UP", 0:"FLAT", -1:"DOWN"}
        active_readable= [
            " → ".join(state_label.get(s,"?") for s in p)
            for p in active_patterns[:12]
        ]

        return {
            "ticker"          : ticker,
            "horizon"         : horizon,
            "last_price"      : round(float(close[-1]), 2),
            "history"         : history,
            "matches"         : matches,
            "consensus"       : consensus,
            "active_patterns" : active_readable,
            "total_patterns"  : len(patterns),
            "matched_patterns": len(active_patterns),
            "method"          : "seq2pat_pattern_overlap",
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Projection error for {ticker}: {e}")
        raise HTTPException(status_code=500, detail=str(e))