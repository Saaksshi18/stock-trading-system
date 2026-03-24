"""
fetch_data.py  (fixed for yfinance 60-day intraday limit)
Fetches last 60 days of 15-min data for all 20 tickers.
"""

import os
import time
import pandas as pd
import yfinance as yf
from loguru import logger
from tqdm import tqdm

TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA",
    "META", "TSLA", "JPM", "V",    "JNJ",
    "UNH",  "XOM",  "WMT",  "PG",   "MA",
    "HD",   "BAC",  "PFE",  "KO",   "NFLX",
]

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)


def fetch_ticker(ticker: str) -> pd.DataFrame:
    try:
        df = yf.download(
            ticker,
            period="60d",        # last 60 days — maximum allowed for 15m
            interval="15m",
            auto_adjust=True,
            progress=False,
        )

        if df.empty:
            logger.warning(f"[{ticker}] No data returned.")
            return pd.DataFrame()

        # Flatten MultiIndex columns (yfinance quirk)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[0] for col in df.columns]

        cols = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in df.columns]
        df = df[cols].copy()
        df.index.name = "Datetime"
        df.sort_index(inplace=True)
        return df

    except Exception as e:
        logger.error(f"[{ticker}] Failed: {e}")
        return pd.DataFrame()


def main():
    logger.info(f"Fetching 15m data (last 60 days) for {len(TICKERS)} tickers...")

    for ticker in tqdm(TICKERS, desc="Tickers"):
        out_path = os.path.join(RAW_DIR, f"{ticker}.csv")

        if os.path.exists(out_path):
            logger.info(f"[{ticker}] Already exists — skipping.")
            continue

        df = fetch_ticker(ticker)

        if df.empty:
            logger.warning(f"[{ticker}] Empty — not saved.")
            continue

        df.to_csv(out_path)
        logger.success(f"[{ticker}] Saved {len(df):,} rows → {out_path}")
        time.sleep(1)   # be polite to the API

    logger.success("Done. Check data/raw/ for CSV files.")


if __name__ == "__main__":
    main()