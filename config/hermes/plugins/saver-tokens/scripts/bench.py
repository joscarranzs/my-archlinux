#!/usr/bin/env python3
"""Benchmark the saver-tokens engine over real captures.

Usage::

    python scripts/bench.py <corpus-dir> [--json out.json]

Each file is fed through ``compress.compress`` with the tool/args declared in
``manifest.json`` inside the corpus dir when present, else as bare text. The
report prints per-file ratios and an aggregate. Files the engine declines count
as 0% saved — declining is a first-class outcome, not a failure.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import compress as C  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--json", type=Path, default=None)
    args = parser.parse_args()

    manifest = {}
    manifest_path = args.corpus / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())

    rows = []
    for path in sorted(args.corpus.iterdir()):
        if not path.is_file() or path.name == "manifest.json":
            continue
        text = path.read_text(errors="replace")
        meta = manifest.get(path.name, {})
        shrink = C.compress(text, tool=meta.get("tool"), args=meta.get("args"),
                            command=meta.get("command"))
        before = C.byte_len(text)
        after = C.byte_len(shrink.text) if shrink else before
        rows.append({
            "file": path.name,
            "kind": shrink.kind if shrink else "declined",
            "before": before,
            "after": after,
            "saved": before - after,
            "pct": round(100 * (before - after) / before, 1) if before else 0.0,
        })

    if not rows:
        print("empty corpus")
        return 1

    width = max(len(r["file"]) for r in rows)
    total_before = sum(r["before"] for r in rows)
    total_after = sum(r["after"] for r in rows)

    print(f"{'file'.ljust(width)}  {'kind':<18} {'before':>9} {'after':>9} {'saved':>7}")
    print("-" * (width + 50))
    for row in rows:
        print(
            f"{row['file'].ljust(width)}  {row['kind']:<18} "
            f"{row['before']:>9,} {row['after']:>9,} {str(row['pct']) + '%':>7}"
        )
    print("-" * (width + 50))
    pct = 100 * (total_before - total_after) / total_before
    print(
        f"{'TOTAL'.ljust(width)}  {'':<18} {total_before:>9,} {total_after:>9,} {str(round(pct, 1)) + '%':>7}"
    )
    print(
        f"\ntokens ~{C.est_tokens('x' * total_before):,} -> "
        f"~{C.est_tokens('x' * total_after):,} at {C.BYTES_PER_TOKEN} bytes/token"
    )

    if args.json:
        args.json.write_text(json.dumps({"rows": rows, "total_pct": round(pct, 1)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
