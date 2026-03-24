"""
pattern_mining.py
=================
Uses Seq2Pat (cloned from https://github.com/fidelity/seq2pat)
to mine frequent sequential patterns from discrete state sequences.

Key fix: Seq2Pat requires all integers > 0, so we remap:
  DOWN (-1) → 1
  FLAT  (0) → 2
  UP    (1) → 3
"""

import os
import json
from typing import List
from loguru import logger

from sequential.seq2pat import Seq2Pat, Attribute

logger.info("Seq2Pat loaded successfully from cloned repo.")


# ── State remapping ───────────────────────────────────────────────────────────
# Seq2Pat requires all values > 0
# Original: DOWN=-1, FLAT=0, UP=1
# Remapped: DOWN=1,  FLAT=2, UP=3

REMAP      = {-1: 1, 0: 2, 1: 3}
REMAP_BACK = { 1:-1, 2: 0, 3: 1}


def remap_sequences(sequences: List[List[int]]) -> List[List[int]]:
    """Convert -1/0/1 states to 1/2/3 for Seq2Pat compatibility."""
    return [[REMAP.get(s, s) for s in seq] for seq in sequences]


def unmap_patterns(patterns: List[List[int]]) -> List[List[int]]:
    """Convert 1/2/3 states back to -1/0/1 for storage and display."""
    return [[REMAP_BACK.get(s, s) for s in pat] for pat in patterns]


# ── Core mining function ──────────────────────────────────────────────────────

def mine_patterns(sequences: List[List[int]],
                  min_support_ratio: float = 0.05,
                  max_len: int = 5) -> List[List[int]]:
    """
    Mine frequent sequential patterns using Seq2Pat.

    Args:
        sequences         : list of integer-encoded state sequences
                            (values can be -1, 0, 1)
        min_support_ratio : minimum fraction of sequences containing
                            the pattern (e.g. 0.05 = 5%)
        max_len           : maximum pattern length

    Returns:
        List of patterns with original -1/0/1 encoding.
        e.g. [[1, 1, -1], [1, 0, 1], [-1, -1, 1], ...]
    """
    n           = len(sequences)
    min_support = max(2, int(n * min_support_ratio))

    logger.info(f"Running Seq2Pat on {n} sequences "
                f"(min_support={min_support}, max_len={max_len})")

    # Remap to positive integers for Seq2Pat
    remapped = remap_sequences(sequences)

    seq2pat  = Seq2Pat(sequences=remapped)
    results  = seq2pat.get_patterns(min_frequency=min_support)

    # results format: [[item1, item2, ..., support_count], ...]
    patterns = []
    for p in results:
        pattern = p[:-1]                       # strip support count
        if 1 < len(pattern) <= max_len:        # length filter
            patterns.append(pattern)

    # Remap back to original -1/0/1 encoding
    patterns = unmap_patterns(patterns)

    logger.success(f"Seq2Pat found {len(patterns)} patterns.")
    return patterns


def mine_patterns_with_constraints(sequences: List[List[int]],
                                   timestamps: List[List[int]],
                                   min_support_ratio: float = 0.05,
                                   min_gap: int = 1,
                                   max_gap: int = 4) -> List[List[int]]:
    """
    Mine patterns with temporal gap constraints using Seq2Pat Attribute.
    Only finds patterns where consecutive items occur within
    min_gap to max_gap bars of each other.

    Args:
        sequences  : state sequences (values -1, 0, 1)
        timestamps : bar-index sequences (same shape as sequences)
        min_gap    : minimum bars between pattern items
        max_gap    : maximum bars between pattern items
    """
    n           = len(sequences)
    min_support = max(2, int(n * min_support_ratio))

    logger.info(f"Running Seq2Pat with gap constraints "
                f"[{min_gap},{max_gap}] on {n} sequences")

    # Remap to positive integers
    remapped = remap_sequences(sequences)

    seq2pat  = Seq2Pat(sequences=remapped)
    gap_attr = Attribute(values=timestamps)

    # Enforce gap constraint between every consecutive pair of items
    seq2pat.add_constraint(min_gap <= gap_attr.gap() <= max_gap)

    results  = seq2pat.get_patterns(min_frequency=min_support)
    patterns = [p[:-1] for p in results if len(p) > 2]

    # Remap back
    patterns = unmap_patterns(patterns)

    logger.success(f"Seq2Pat (constrained) found {len(patterns)} patterns.")
    return patterns


# ── Sliding-window sequence builder ──────────────────────────────────────────

def sequences_from_series(states: List[int],
                           window: int = 20) -> List[List[int]]:
    """
    Split a flat state list into overlapping windows.
    This is the input format Seq2Pat expects.

    Example:
        states = [1, 0, -1, 1, 1, 0]
        window = 3
        → [[1,0,-1], [0,-1,1], [-1,1,1], [1,1,0]]
    """
    return [states[i: i + window]
            for i in range(len(states) - window + 1)]


def timestamps_from_series(n_states: int,
                            window: int = 20) -> List[List[int]]:
    """
    Build matching bar-index sequences for gap constraint mining.
    Each value is the bar index within the window.
    """
    indices = list(range(n_states))
    return [indices[i: i + window]
            for i in range(n_states - window + 1)]


# ── Save / load ───────────────────────────────────────────────────────────────

def save_patterns(patterns: List[List[int]], path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(patterns, f)
    logger.info(f"Patterns saved → {path}  ({len(patterns)} patterns)")


def load_patterns(path: str) -> List[List[int]]:
    with open(path) as f:
        patterns = json.load(f)
    logger.info(f"Patterns loaded ← {path}  ({len(patterns)} patterns)")
    return patterns