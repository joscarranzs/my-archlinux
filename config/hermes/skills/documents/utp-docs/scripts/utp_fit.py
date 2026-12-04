#!/usr/bin/env python3
"""Text fitting for slides: estimate wrapped lines with real font metrics.

PowerPoint only applies autofit when the file is opened and the user triggers
it, so decks built programmatically overflow silently. This module measures with
Carlito, the metric-compatible clone of Calibri shipped by the official UTP
templates, and lets the builders shrink text until it fits.
"""

from __future__ import annotations

import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

FONT_CANDIDATES = {
    "Calibri": ["Carlito-Regular.ttf", "Carlito.ttf", "DejaVuSans.ttf"],
    "Calibri Light": ["Carlito-Regular.ttf", "DejaVuSans.ttf"],
    "Arial": ["LiberationSans-Regular.ttf", "DejaVuSans.ttf"],
    "Times New Roman": ["LiberationSerif-Regular.ttf", "DejaVuSerif.ttf"],
}
BOLD_CANDIDATES = {
    "Calibri": ["Carlito-Bold.ttf", "DejaVuSans-Bold.ttf"],
    "Calibri Light": ["Carlito-Bold.ttf", "DejaVuSans-Bold.ttf"],
    "Arial": ["LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
    "Times New Roman": ["LiberationSerif-Bold.ttf", "DejaVuSerif-Bold.ttf"],
}


@lru_cache(maxsize=1)
def _font_dirs() -> list[Path]:
    dirs = [Path.home() / ".local/share/fonts", Path.home() / ".fonts", Path("/usr/share/fonts")]
    found = []
    for d in dirs:
        if d.exists():
            found.append(d)
    try:
        out = subprocess.run(["fc-list", "-f", "%{file}\n"], capture_output=True, text=True, timeout=10)
        for line in out.stdout.splitlines():
            if line.strip():
                found.append(Path(line.strip()).parent)
    except Exception:
        pass
    return list(dict.fromkeys(found))


def font_file(family: str, bold: bool = False) -> Path | None:
    table = BOLD_CANDIDATES if bold else FONT_CANDIDATES
    names = table.get(family, table["Calibri"])
    for name in names:
        for d in _font_dirs():
            for candidate in (d / name, *d.rglob(name)):
                if candidate.exists():
                    return candidate
    return None


@lru_cache(maxsize=256)
def _load(family: str, bold: bool, size_px: int):
    path = font_file(family, bold)
    if path is None:
        return ImageFont.load_default()
    return ImageFont.truetype(str(path), size_px)


def measure(text: str, family: str, bold: bool, size_pt: float, width_pt: float) -> tuple[int, float]:
    """Return (line count, widest line width in pt) for text wrapped in width_pt."""
    scale = 4  # measure at 4x for sub-point accuracy, then divide back
    size_px = max(4, int(round(size_pt * scale)))
    font = _load(family, bold, size_px)
    max_px = width_pt * scale
    lines = 0
    widest = 0.0
    for hard_line in text.split("\n"):
        words = hard_line.split(" ")
        current = ""
        lines += 1
        for word in words:
            candidate = f"{current} {word}".strip()
            w = font.getlength(candidate)
            if w <= max_px or not current:
                current = candidate
                widest = max(widest, w)
            else:
                lines += 1
                current = word
                widest = max(widest, font.getlength(word))
    return lines, widest / scale


def block_height(items, family: str, bold: bool, size_pt: float, width_pt: float,
                 line_spacing: float = 1.18, space_after_pt: float = 0) -> float:
    """Estimated height in pt of a list of (text, level) items."""
    total = 0.0
    for text, level in items:
        indent = 0.9 * size_pt * level
        lines, _ = measure(text, family, bold, size_pt, width_pt - indent)
        total += lines * size_pt * line_spacing + space_after_pt
    return total


def block_height_sized(items, family: str, width_pt: float, line_spacing: float = 1.18,
                       space_after_pt: float = 0) -> float:
    """items: (text, level, size_pt). Sum of heights with mixed sizes."""
    total = 0.0
    for text, level, size in items:
        indent = 0.9 * size * level
        lines, _ = measure(text, family, False, size, width_pt - indent)
        total += lines * size * line_spacing + space_after_pt
    return total


def fit(items, family: str, width_pt: float, height_pt: float, start_pt: float = 24,
        min_pt: float = 14, bold: bool = False, line_spacing: float = 1.18,
        space_after_pt: float = 6) -> tuple[float, bool]:
    """Largest font size in [min_pt, start_pt] whose block fits. Returns (size, fits)."""
    size = start_pt
    while size > min_pt:
        if block_height(items, family, bold, size, width_pt, line_spacing, space_after_pt) <= height_pt:
            return size, True
        size -= 1
    fits = block_height(items, family, bold, min_pt, width_pt, line_spacing, space_after_pt) <= height_pt
    return min_pt, fits


if __name__ == "__main__":
    items = [("Implementación de un sistema de monitoreo con Nagios Core para la red del Campus Central", 0),
             ("Objetivos específicos del proyecto", 1)]
    print("font:", font_file("Calibri"), font_file("Calibri", bold=True))
    for size in (24, 22, 20, 18, 16):
        print(size, round(block_height(items, "Calibri", False, size, 800), 1),
              measure(items[0][0], "Calibri", False, size, 800))
    print(fit(items, "Calibri", 800, 260))
