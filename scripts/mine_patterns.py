"""
mine_patterns.py
================
Runs sequential pattern mining on all processed sequence CSVs.
Saves per-ticker patterns AND a merged global pattern set.
"""

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import json
import pandas as pd
from loguru import logger
from tqdm   import tqdm

from backend.pattern_mining import mine_patterns, sequences_from_series, save_patterns

PROC_DIR    = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
PATTERN_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "patterns")
os.makedirs(PATTERN_DIR, exist_ok=True)

MIN_SUPPORT_RATIO = 0.05   # 5 % of windows must contain pattern
WINDOW_SIZE       = 20


def main():
    seq_files = [f for f in os.listdir(PROC_DIR) if f.endswith("_sequences.csv")]
    if not seq_files:
        logger.error("No sequence files found. Run process_data.py first.")
        return

    all_patterns = []

    for fname in tqdm(seq_files, desc="Mining"):
        ticker = fname.replace("_sequences.csv", "")
        df     = pd.read_csv(os.path.join(PROC_DIR, fname))

        # Use price_state column for mining
        states    = df["price_state"].tolist()
        sequences = sequences_from_window(states, WINDOW_SIZE)

        if len(sequences) < 10:
            logger.warning(f"[{ticker}] Too few sequences – skipping.")
            continue

        patterns  = mine_patterns(sequences, min_support_ratio=MIN_SUPPORT_RATIO)
        save_patterns(patterns, os.path.join(PATTERN_DIR, f"{ticker}_patterns.json"))
        all_patterns.extend(patterns)

    # Deduplicate global patterns
    unique = [list(p) for p in set(tuple(p) for p in all_patterns)]
    save_patterns(unique, os.path.join(PATTERN_DIR, "global_patterns.json"))
    logger.success(f"Global pattern set: {len(unique)} unique patterns.")


def sequences_from_window(states, window):
    return [states[i:i+window] for i in range(len(states) - window + 1)]


if __name__ == "__main__":
    main()
