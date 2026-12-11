#!/usr/bin/env python3
"""Sentence-length distribution of a text file, for before/after comparison.

Usage: python3 rhythm_check.py FILE [--json]
"""

from __future__ import annotations

import json
import re
import statistics
import sys

SENTENCE = re.compile(r"(?<=[.!?…])\s+")


def analyze(text: str) -> dict:
    sentences = [s for s in SENTENCE.split(text.strip()) if s.strip()]
    lengths = [len(s.split()) for s in sentences]
    if not lengths:
        return {"sentences": 0}
    total = len(lengths)
    return {
        "sentences": total,
        "mean": round(statistics.mean(lengths), 1),
        "median": statistics.median(lengths),
        "min": min(lengths),
        "max": max(lengths),
        "stdev": round(statistics.pstdev(lengths), 1),
        "short_le_10": round(sum(1 for n in lengths if n <= 10) / total, 2),
        "long_ge_30": round(sum(1 for n in lengths if n >= 30) / total, 2),
        # The machine fingerprint: everything inside a narrow band.
        "band_18_25": round(sum(1 for n in lengths if 18 <= n <= 25) / total, 2),
        "lengths": lengths,
    }


def main() -> int:
    if len(sys.argv) < 2:
        text = sys.stdin.read()
        stats = analyze(text)
    else:
        with open(sys.argv[1], encoding="utf-8") as handle:
            stats = analyze(handle.read())
    if "--json" in sys.argv:
        print(json.dumps(stats, ensure_ascii=False))
    else:
        for key, value in stats.items():
            if key != "lengths":
                print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
