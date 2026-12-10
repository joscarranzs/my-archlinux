#!/usr/bin/env python3
"""WCAG contrast checker for a pair or a token file.

Usage:
  contrast.py --pair '#1a1a1a' '#fafafa' [--large] [--level AA|AAA]
  contrast.py --file tokens.json [--level AA|AAA] [--large]

Token file shapes accepted: {"pairs": [{"fg": "#111", "bg": "#fff", "large": false}]}
or a nested mapping of hex colours, in which case text-*/fg-* keys are tested against
bg-*/surface-* keys and anything unclassified is reported as skipped.
Exit codes: 0 all required pairs pass, 1 some fail, 2 bad input. Stdlib only.
"""

import argparse
import json
import re
import sys

HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3,8})$")
THRESHOLDS = {"AA": (4.5, 3.0), "AAA": (7.0, 4.5)}


def parse_hex(value: str):
    match = HEX_RE.match(value.strip())
    if not match:
        raise ValueError(f"not a hex colour: {value!r}")
    digits = match.group(1)
    if len(digits) == 3:
        digits = "".join(c * 2 for c in digits)
    elif len(digits) == 4:
        digits = "".join(c * 2 for c in digits)
    if len(digits) == 8:
        digits = digits[:6]  # alpha ignored: composited backgrounds must be resolved first
    if len(digits) != 6:
        raise ValueError(f"bad hex length: {value!r}")
    return tuple(int(digits[i:i + 2], 16) for i in (0, 2, 4))


def luminance(rgb) -> float:
    def channel(value: float) -> float:
        c = value / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def flatten(obj, prefix=""):
    """Every string value in a nested mapping, as name -> value."""
    flat = {}
    if isinstance(obj, dict):
        for key, value in obj.items():
            name = f"{prefix}{key}"
            if isinstance(value, str):
                flat[name] = value
            elif isinstance(value, (dict, list)):
                flat.update(flatten(value, f"{name}."))
    elif isinstance(obj, list):
        for idx, value in enumerate(obj):
            flat.update(flatten(value, f"{prefix}{idx}."))
    return flat


def check_pairs(pairs, level: str):
    normal, large = THRESHOLDS[level]
    failures = 0
    for label, fg, bg, is_large in pairs:
        need = large if is_large else normal
        try:
            value = ratio(parse_hex(fg), parse_hex(bg))
        except ValueError as exc:
            print(f"ERROR {label}: {exc}")
            failures += 1
            continue
        verdict = "PASS" if value >= need else "FAIL"
        failures += verdict == "FAIL"
        size = "large" if is_large else "text"
        print(f"{verdict} {label:<32} {fg:>9} on {bg:<9} {value:5.2f}:1  needs {need}:1 ({size})")
    return failures


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", nargs=2, metavar=("FG", "BG"))
    ap.add_argument("--file")
    ap.add_argument("--level", choices=sorted(THRESHOLDS), default="AA")
    ap.add_argument("--large", action="store_true")
    args = ap.parse_args()

    if args.pair:
        failures = check_pairs([("pair", args.pair[0], args.pair[1], args.large)], args.level)
        return 1 if failures else 0

    if not args.file:
        print("usage: contrast.py --pair FG BG | --file tokens.json", file=sys.stderr)
        return 2

    try:
        data = json.loads(open(args.file, encoding="utf-8").read())
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR cannot read {args.file}: {exc}", file=sys.stderr)
        return 2

    pairs = []
    if isinstance(data, dict) and isinstance(data.get("pairs"), list):
        for item in data["pairs"]:
            if isinstance(item, dict) and "fg" in item and "bg" in item:
                pairs.append((item.get("label", "pair"), item["fg"], item["bg"], bool(item.get("large"))))
    else:
        colours = {k: v for k, v in flatten(data).items() if HEX_RE.match(v.strip())}
        fg_words = ("text", "fg", "ink", "content", "label", "link")
        bg_words = ("bg", "background", "surface", "canvas", "paper", "backdrop")
        fg = {k: v for k, v in colours.items() if any(w in k.lower() for w in fg_words)}
        bg = {k: v for k, v in colours.items()
              if any(w in k.lower() for w in bg_words) and k not in fg}
        for name_a, a in fg.items():
            for name_b, b in bg.items():
                pairs.append((f"{name_a} on {name_b}", a, b, args.large))
        skipped = sorted(set(colours) - set(fg) - set(bg))
        if skipped:
            print(f"note: {len(skipped)} colour(s) not classifiable as text or background "
                  f"({', '.join(skipped)}); declare them in \"pairs\" to test them", file=sys.stderr)

    if not pairs:
        print(f"ERROR no colour pairs found in {args.file}", file=sys.stderr)
        return 2

    failures = check_pairs(pairs, args.level)
    print(f"\n{len(pairs) - failures}/{len(pairs)} pairs pass WCAG {args.level}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
