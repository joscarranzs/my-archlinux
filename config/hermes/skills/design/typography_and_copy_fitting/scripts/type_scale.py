#!/usr/bin/env python3
"""Modular type scale and copy fitting with real font metrics.

Usage:
  type_scale.py --base 16 --ratio 1.25 --steps 6
  type_scale.py --text "..." --box 640x220 --max-lines 3 --font <path-or-family>

Without --text it prints a scale. With --text it returns the largest size at which the
string wraps into at most --max-lines lines inside the box, measured with PIL metrics.
Exit codes: 0 ok, 1 nothing fits, 2 bad input. Needs PIL and a resolvable font file.
"""

import argparse
import shutil
import subprocess
import sys


def resolve_font(value: str) -> str:
    if "/" in value:
        return value
    if shutil.which("fc-match"):
        res = subprocess.run(["fc-match", "-f", "%{file}", value], capture_output=True, text=True, check=False)
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    raise SystemExit(f"FAIL  cannot resolve font {value!r}")


def scale(base: float, ratio: float, steps: int):
    rows = []
    for step in range(-steps, steps + 1):
        size = base * (ratio ** step)
        line_height = 1.15 if size >= 32 else (1.35 if size >= 20 else 1.5)
        name = {0: "body", -1: "small", -2: "caption", 1: "h4", 2: "h3", 3: "h2", 4: "h1"}.get(step, f"step{step:+d}")
        rows.append((name, round(size), round(size * line_height), line_height))
    return rows


def wrap(lines_of_words, font, max_width: float):
    lines, current = [], ""
    for word in lines_of_words:
        candidate = f"{current} {word}".strip()
        if font.getlength(candidate) <= max_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=float, default=16)
    ap.add_argument("--ratio", type=float, default=1.25)
    ap.add_argument("--steps", type=int, default=5)
    ap.add_argument("--text")
    ap.add_argument("--box", help="WxH in px, e.g. 640x220")
    ap.add_argument("--max-lines", type=int, default=3)
    ap.add_argument("--font", default="sans")
    args = ap.parse_args()

    if not args.text:
        print(f"scale  base {args.base:g}px  ratio {args.ratio:g}")
        print(f"{'step':<8}{'size':>6}{'lh px':>8}{'lh':>6}")
        for name, size, lh_px, lh in scale(args.base, args.ratio, args.steps):
            print(f"{name:<8}{size:>6}{lh_px:>8}{lh:>6.2f}")
        return 0

    if not args.box:
        print("ERROR --box WxH is required with --text", file=sys.stderr)
        return 2
    try:
        width, height = (float(v) for v in args.box.lower().split("x"))
    except ValueError:
        print(f"ERROR bad --box {args.box!r}, use WxH", file=sys.stderr)
        return 2

    from PIL import ImageFont  # imported late so the scale mode works without PIL

    font_path = resolve_font(args.font)
    words = args.text.split()
    best = None
    for size in range(int(height), 7, -1):
        font = ImageFont.truetype(font_path, size)
        lines = wrap(words, font, width)
        tallest_word = max((font.getlength(w) for w in words), default=0)
        block_height = lines[0:1] and len(lines) * size * 1.2
        if len(lines) <= args.max_lines and tallest_word <= width and block_height <= height:
            best = (size, lines)
            break

    if not best:
        print(f"FAIL  no size >= 8 fits {len(words)} words into {args.box} in {args.max_lines} lines")
        return 1

    size, lines = best
    print(f"font    {font_path}")
    print(f"fits    {size}px, {len(lines)} lines, block ~{size * 1.2 * len(lines):.0f}px tall in {args.box}")
    for line in lines:
        print(f"  {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
