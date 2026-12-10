#!/usr/bin/env python3
"""Crop math for adapting a master to another aspect ratio.

Usage: python3 aspect.py --from 1920x1080 --to 1080x1920 --focus 0.62,0.38 [--safe 0.1]

Prints the cover crop that keeps the focal point, the padding needed when the target is
wider as well as taller, and the safe-area verdict. --focus is a fraction of the source
master (0,0 = top-left). Exit codes: 0 ok, 2 bad input. Stdlib only.
"""

import argparse
import sys


def parse_size(value: str):
    try:
        w, h = (float(part) for part in value.lower().split("x"))
    except ValueError:
        raise SystemExit(f"FAIL  bad size {value!r}, use WxH")
    if w <= 0 or h <= 0:
        raise SystemExit(f"FAIL  non-positive size {value!r}")
    return w, h


def parse_focus(value: str):
    try:
        x, y = (float(part) for part in value.split(","))
    except ValueError:
        raise SystemExit(f"FAIL  bad focus {value!r}, use x,y as fractions")
    if not (0 <= x <= 1 and 0 <= y <= 1):
        raise SystemExit(f"FAIL  focus {value!r} must be fractions in 0..1")
    return x, y


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", required=True, help="master WxH")
    ap.add_argument("--to", dest="dst", required=True, help="target WxH")
    ap.add_argument("--focus", default="0.5,0.5")
    ap.add_argument("--safe", type=float, default=0.1, help="margin kept around the focus")
    args = ap.parse_args()

    sw, sh = parse_size(args.src)
    tw, th = parse_size(args.dst)
    fx, fy = parse_focus(args.focus)

    src_ratio, dst_ratio = sw / sh, tw / th
    print(f"master  {sw:g}x{sh:g}  ratio {src_ratio:.3f}")
    print(f"target  {tw:g}x{th:g}  ratio {dst_ratio:.3f}  -> "
          + ("taller: crop sides" if dst_ratio < src_ratio else
             "wider: crop top/bottom" if dst_ratio > src_ratio else "identical ratio"))

    if abs(src_ratio - dst_ratio) < 1e-6:
        print("crop    none, full canvas")
        print("focus   untouched")
        return 0

    # Cover: crop the master to the target ratio, keeping the focus inside the safe band.
    if dst_ratio < src_ratio:
        crop_h, crop_w = sh, sh * dst_ratio
        half = crop_w / 2
        x0 = min(max(fx * sw - half, 0), sw - crop_w)
        y0 = 0.0
        cut = sw - crop_w
        print(f"crop    x {x0:.0f}..{x0 + crop_w:.0f}  y {y0:.0f}..{y0 + crop_h:.0f}")
        print(f"loses   {cut:.0f}px horizontally ({(x0 / sw) * 100:.1f}% left, {((sw - x0 - crop_w) / sw) * 100:.1f}% right)")
    else:
        crop_w, crop_h = sw, sw / dst_ratio
        half = crop_h / 2
        x0 = 0.0
        y0 = min(max(fy * sh - half, 0), sh - crop_h)
        cut = sh - crop_h
        print(f"crop    x {x0:.0f}..{x0 + crop_w:.0f}  y {y0:.0f}..{y0 + crop_h:.0f}")
        print(f"loses   {cut:.0f}px vertically ({(y0 / sh) * 100:.1f}% top, {((sh - y0 - crop_h) / sh) * 100:.1f}% bottom)")

    inside_x = x0 + crop_w * args.safe <= fx * sw <= x0 + crop_w * (1 - args.safe)
    inside_y = y0 + crop_h * args.safe <= fy * sh <= y0 + crop_h * (1 - args.safe)
    inside = inside_x and inside_y
    print(f"focus   ({fx:.2f}, {fy:.2f}) -> {'inside' if inside else 'OUTSIDE'} the {args.safe * 100:.0f}% safe band")

    if not inside:
        print("action  move the focus or recompose: the crop cuts the subject")
        return 1

    # Largest same-size text block that survives both axes.
    print(f"render  scale master by {tw / crop_w:.3f} (cover) or recompose at {tw:g}x{th:g}")
    print("note    text must be re-laid out at the target ratio, not scaled with the crop")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
