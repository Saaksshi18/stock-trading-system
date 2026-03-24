"""
process_data.py
===============
Reads raw CSVs, builds discrete state sequences, and saves to data/processed/.
"""

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd
from loguru import logger
from tqdm   import tqdm
from backend.features import export_sequences

RAW_DIR  = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PROC_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")


def main():
    csv_files = [f for f in os.listdir(RAW_DIR) if f.endswith(".csv")]
    if not csv_files:
        logger.error(f"No CSV files found in {RAW_DIR}. Run fetch_data.py first.")
        return

    for fname in tqdm(csv_files, desc="Processing"):
        ticker = fname.replace(".csv", "")
        df     = pd.read_csv(os.path.join(RAW_DIR, fname),
                             index_col="Datetime", parse_dates=True)
        df.sort_index(inplace=True)
        export_sequences(ticker, df, PROC_DIR)

    logger.success("Processing complete.")


if __name__ == "__main__":
    main()
