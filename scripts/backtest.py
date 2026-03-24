"""
backtest.py
===========
Simple vectorised backtester.
Runs the trained model in walk-forward mode over the last N days of each ticker
and reports strategy returns vs buy-and-hold.
"""

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy  as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from loguru import logger
from tqdm   import tqdm

from backend.features       import build_feature_matrix, compute_indicators
from backend.pattern_mining import load_patterns
from backend.model          import load_model, LABEL_MAP

RAW_DIR     = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PATTERN_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "patterns")
GLOBAL_PATS = os.path.join(PATTERN_DIR, "global_patterns.json")
OUT_DIR     = os.path.join(os.path.dirname(__file__), "..", "models")


def backtest_ticker(ticker: str, df: pd.DataFrame,
                    patterns, model, feature_names) -> pd.DataFrame:
    """
    Generates predictions for the test portion (last 20 %) and
    simulates a simple long-only strategy:
      BUY  → hold the next bar (long)
      SELL → skip (flat / short)
      HOLD → flat
    """
    X, y = build_feature_matrix(df, patterns)

    # Align columns
    for col in feature_names:
        if col not in X.columns:
            X[col] = 0.0
    X = X[feature_names]

    split    = int(len(X) * 0.8)
    X_test   = X.iloc[split:].values.astype(np.float32)
    preds    = model.predict(X_test)

    # Match Close prices to test indices
    close    = df["Close"].reindex(X.index[split:])
    ret      = close.pct_change().shift(-1).fillna(0)   # next-bar return

    # Strategy return: go long when signal = BUY(2)
    strategy_ret = ret.values * (preds == 2).astype(float)
    hold_ret     = ret.values

    result = pd.DataFrame({
        "datetime"    : X.index[split:],
        "close"       : close.values,
        "signal"      : [LABEL_MAP[p] for p in preds],
        "bar_return"  : ret.values,
        "strategy_ret": strategy_ret,
        "hold_ret"    : hold_ret,
    })
    result["cum_strategy"] = (1 + result["strategy_ret"]).cumprod()
    result["cum_hold"]     = (1 + result["hold_ret"]    ).cumprod()
    return result


def plot_results(ticker: str, result: pd.DataFrame, out_path: str):
    fig, axes = plt.subplots(2, 1, figsize=(14, 8),
                             facecolor="#0d1117", gridspec_kw={"hspace": 0.4})
    colors = {"BUY": "#00c853", "HOLD": "#ffd600", "SELL": "#ff1744"}

    for ax in axes:
        ax.set_facecolor("#161b22")
        ax.tick_params(colors="#8b949e")
        for spine in ax.spines.values():
            spine.set_edgecolor("#30363d")

    # Price + signals
    ax1 = axes[0]
    ax1.plot(result["datetime"], result["close"], color="#58a6ff", lw=1.2, label="Price")
    for sig, color in colors.items():
        mask = result["signal"] == sig
        ax1.scatter(result["datetime"][mask], result["close"][mask],
                    color=color, s=12, zorder=5, label=sig)
    ax1.set_title(f"{ticker} – Price & Signals", color="#e6edf3", fontsize=13)
    ax1.legend(facecolor="#0d1117", labelcolor="#e6edf3", fontsize=8)

    # Cumulative returns
    ax2 = axes[1]
    ax2.plot(result["datetime"], result["cum_strategy"],
             color="#00c853", lw=1.5, label="Strategy")
    ax2.plot(result["datetime"], result["cum_hold"],
             color="#58a6ff", lw=1.5, label="Buy & Hold", linestyle="--")
    ax2.axhline(1.0, color="#8b949e", lw=0.8, linestyle=":")
    ax2.set_title("Cumulative Returns", color="#e6edf3", fontsize=13)
    ax2.legend(facecolor="#0d1117", labelcolor="#e6edf3", fontsize=8)
    ax2.set_ylabel("Growth of $1", color="#8b949e")

    plt.savefig(out_path, dpi=120, bbox_inches="tight", facecolor="#0d1117")
    plt.close()
    logger.info(f"[{ticker}] Chart saved → {out_path}")


def main():
    if not os.path.exists(GLOBAL_PATS):
        logger.error("Patterns not found. Run mine_patterns.py first.")
        return

    patterns      = load_patterns(GLOBAL_PATS)
    model, f_names = load_model()

    summary = []
    csv_files = [f for f in os.listdir(RAW_DIR) if f.endswith(".csv")]

    for fname in tqdm(csv_files, desc="Backtesting"):
        ticker = fname.replace(".csv", "")
        df = pd.read_csv(os.path.join(RAW_DIR, fname),
                         index_col="Datetime", parse_dates=True)
        df.sort_index(inplace=True)

        try:
            result = backtest_ticker(ticker, df, patterns, model, f_names)
            strat_total  = result["cum_strategy"].iloc[-1]
            hold_total   = result["cum_hold"].iloc[-1]
            alpha        = strat_total - hold_total

            summary.append({
                "ticker"        : ticker,
                "strategy_return": round(float(strat_total - 1) * 100, 2),
                "holdreturn"    : round(float(hold_total  - 1) * 100, 2),
                "alpha_pct"     : round(float(alpha)       * 100, 2),
            })
            plot_results(ticker, result,
                         os.path.join(OUT_DIR, f"{ticker}_backtest.png"))
        except Exception as e:
            logger.warning(f"[{ticker}] backtest failed: {e}")

    df_sum = pd.DataFrame(summary).sort_values("alpha_pct", ascending=False)
    print("\n── Backtest Summary ──────────────────────────────────")
    print(df_sum.to_string(index=False))
    df_sum.to_csv(os.path.join(OUT_DIR, "backtest_summary.csv"), index=False)
    logger.success("Backtest complete.")


if __name__ == "__main__":
    main()
