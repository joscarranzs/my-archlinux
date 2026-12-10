#!/usr/bin/env python3
"""Harvest brand tokens from assets: palette from rasters, values from CSS/SVG.

Usage: python3 brand_audit.py <file-or-dir> [--json] [--colors N] [--min-share X]

Rasters (png/jpg/webp) are quantised with PIL (median cut) and reported as hex +
share of area; text sources (.css/.svg/.scss/.html/.json) are scanned for hex, rgb(),
font-family, border-radius and gap values. Nothing is invented: absent values are listed
under "missing". Exit codes: 0 ok, 2 unreadable path. PIL is required for rasters only.
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

RASTER = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
TEXT = {".css", ".scss", ".svg", ".html", ".htm", ".json", ".md"}
HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b")
RGB_RE = re.compile(r"rgba?\(\s*\d+\s*,\s*\d+\s*,\s*\d+[^)]*\)")
FONT_RE = re.compile(r"font-family\s*:\s*([^;\n}]+)")
RADIUS_RE = re.compile(r"border-radius\s*:\s*([^;\n}]+)")
GAP_RE = re.compile(r"\b(?:gap|column-gap|row-gap|margin|padding)\s*:\s*([^;\n}]+)")


def normalise(hex_value: str) -> str:
    digits = hex_value.lstrip("#").lower()
    if len(digits) == 3:
        digits = "".join(c * 2 for c in digits)
    return "#" + digits[:6] if len(digits) in (6, 8) else hex_value.lower()


def palette_from_image(path: Path, colors: int, min_share: float):
    try:
        from PIL import Image
    except ImportError:
        return {"error": f"PIL missing, cannot sample {path.name}"}
    with Image.open(path) as img:
        rgb = img.convert("RGB")
        small = rgb.copy()
        small.thumbnail((512, 512))
        quant = small.quantize(colors=colors, method=Image.MEDIANCUT)
        palette = quant.getpalette() or []
        getter = getattr(quant, "get_flattened_data", quant.getdata)
        counts = Counter(getter())
        total = sum(counts.values()) or 1
        out = []
        for index, count in counts.most_common(colors):
            share = count / total
            if share < min_share:
                continue
            r, g, b = palette[index * 3:index * 3 + 3]
            out.append({"hex": f"#{r:02x}{g:02x}{b:02x}", "share": round(share, 3)})
        return {"file": str(path), "size": list(img.size), "palette": out}


def strings_from_text(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    return {
        "file": str(path),
        "hex": sorted({normalise(m) for m in HEX_RE.findall(text)}),
        "rgb": sorted(set(RGB_RE.findall(text))),
        "font_family": sorted({v.strip().strip("'\"") for v in FONT_RE.findall(text)}),
        "radius": sorted({v.strip() for v in RADIUS_RE.findall(text)}),
        "spacing": sorted({v.strip() for v in GAP_RE.findall(text)}),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--colors", type=int, default=8)
    ap.add_argument("--min-share", type=float, default=0.02)
    args = ap.parse_args()

    root = Path(args.path).expanduser()
    if not root.exists():
        print(f"FAIL  {root}: no such file or directory", file=sys.stderr)
        return 2
    files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())

    report = {"rasters": [], "text": [], "missing": [], "ignored": []}
    for path in files:
        suffix = path.suffix.lower()
        if suffix in RASTER:
            report["rasters"].append(palette_from_image(path, args.colors, args.min_share))
        elif suffix in TEXT:
            report["text"].append(strings_from_text(path))
        else:
            report["ignored"].append(str(path))

    seen_hex = {h for entry in report["text"] for h in entry["hex"]}
    fonts = {f for entry in report["text"] for f in entry["font_family"]}
    spacing = {s for entry in report["text"] for s in entry["spacing"]}
    if not report["text"]:
        report["missing"].append("text sources: none included (image-only audit)")
    else:
        if not seen_hex:
            report["missing"].append("colours: no hex/rgb found in text sources")
        if not fonts:
            report["missing"].append("typography: no font-family found")
        if not spacing:
            report["missing"].append("spacing: no gap/padding/margin found")

    if args.json:
        print(json.dumps(report, indent=2))
        return 0

    for entry in report["rasters"]:
        if "error" in entry:
            print(f"WARN  {entry['error']}")
            continue
        print(f"{entry['file']}  {entry['size'][0]}x{entry['size'][1]}")
        for colour in entry["palette"]:
            print(f"  {colour['hex']}  {colour['share'] * 100:5.1f}%")
    for entry in report["text"]:
        if not entry["hex"]:
            continue
        print(f"{entry['file']}  {len(entry['hex'])} hex values")
    if seen_hex:
        print("unique hex:", " ".join(sorted(seen_hex)))
    if fonts:
        print("font-family:", " | ".join(sorted(fonts)))
    for missing in report["missing"]:
        print(f"MISSING {missing}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
