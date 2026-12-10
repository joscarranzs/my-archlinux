#!/usr/bin/env python3
"""CVSS v3.1 base score from a vector string, with optional finding validation.

Usage:
  cvss.py --vector 'CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H'
  cvss.py --vector '...' --json

The score is computed with the specification's formulas (including the scope-changed case)
so a report never states a score that disagrees with its vector. Stdlib only.
Exit codes: 0 ok, 2 invalid vector.
"""

import argparse
import json
import math
import sys

AV = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}
AC = {"L": 0.77, "H": 0.44}
UI = {"N": 0.85, "R": 0.62}
CIA = {"H": 0.56, "L": 0.22, "N": 0.0}
PR_UNCHANGED = {"N": 0.85, "L": 0.62, "H": 0.27}
PR_CHANGED = {"N": 0.85, "L": 0.68, "H": 0.5}
REQUIRED = ("AV", "AC", "PR", "UI", "S", "C", "I", "A")


def roundup(value: float) -> float:
    whole = round(value * 100000)
    if whole % 10000 == 0:
        return whole / 100000.0
    return (math.floor(whole / 10000) + 1) / 10.0


def severity(score: float) -> str:
    if score == 0:
        return "none"
    if score < 4:
        return "low"
    if score < 7:
        return "medium"
    if score < 9:
        return "high"
    return "critical"


def parse(vector: str):
    parts = {}
    for chunk in vector.strip().split("/"):
        if ":" in chunk:
            key, _, value = chunk.partition(":")
            parts[key.upper()] = value.upper()
    missing = [key for key in REQUIRED if key not in parts]
    if missing:
        raise ValueError(f"missing metric(s): {', '.join(missing)}")
    if parts["AV"] not in AV:
        raise ValueError(f"bad AV {parts['AV']}")
    if parts["AC"] not in AC:
        raise ValueError(f"bad AC {parts['AC']}")
    if parts["UI"] not in UI:
        raise ValueError(f"bad UI {parts['UI']}")
    if parts["S"] not in {"U", "C"}:
        raise ValueError(f"bad S {parts['S']}")
    for metric in ("C", "I", "A"):
        if parts[metric] not in CIA:
            raise ValueError(f"bad {metric} {parts[metric]}")
    table = PR_CHANGED if parts["S"] == "C" else PR_UNCHANGED
    if parts["PR"] not in table:
        raise ValueError(f"bad PR {parts['PR']} for S:{parts['S']}")
    return parts


def score(parts):
    changed = parts["S"] == "C"
    pr = (PR_CHANGED if changed else PR_UNCHANGED)[parts["PR"]]
    iss = 1 - ((1 - CIA[parts["C"]]) * (1 - CIA[parts["I"]]) * (1 - CIA[parts["A"]]))
    if changed:
        impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15
    else:
        impact = 6.42 * iss
    exploitability = 8.22 * AV[parts["AV"]] * AC[parts["AC"]] * pr * UI[parts["UI"]]
    if impact <= 0:
        base = 0.0
    elif changed:
        base = roundup(min(1.08 * (impact + exploitability), 10))
    else:
        base = roundup(min(impact + exploitability, 10))
    return base, impact, exploitability


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vector", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    try:
        parts = parse(args.vector)
    except ValueError as exc:
        print(f"FAIL  invalid vector: {exc}", file=sys.stderr)
        return 2

    base, impact, exploitability = score(parts)
    payload = {
        "vector": "CVSS:3.1/" + "/".join(f"{k}:{v}" for k, v in parts.items()),
        "score": base, "severity": severity(base),
        "impact": round(impact, 3), "exploitability": round(exploitability, 3),
    }
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"vector    {payload['vector']}")
        print(f"score     {base:.1f} ({payload['severity']})")
        print(f"impact    {impact:.3f}   exploitability {exploitability:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
