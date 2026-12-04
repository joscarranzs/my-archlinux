#!/usr/bin/env python3
"""Flat line icons in the UTP palette, drawn with PIL.

Decks made with `cards` read much better with a mark above each title, and the
official templates ship none. These are drawn here instead of pulled from an icon
set so the stroke colour matches the identity manual and nothing has to be licensed.

Two details that matter and are easy to get wrong:

- the drawing is cropped to its alpha bounding box and then **resized** (never
  `thumbnail`, which does not enlarge) so the mark fills the PNG canvas. A 512 px
  canvas with big transparent margins renders at half the size you asked for.
- strokes stay thick (16 px at 512) because the icon is shown at 0.6–0.9 in.

Usage:
    python3 utp_icons.py assets/ [--color lila|vino] [--size 512] [--only gear,server]
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw

RESAMPLE = Image.Resampling.LANCZOS

COLORS = {"lila": (51, 0, 111, 255), "vino": (81, 3, 79, 255)}
PAPER = (255, 255, 255, 255)


def canvas(size: int):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def save(im: Image.Image, name: str, outdir: Path) -> None:
    """Trim the transparent margin so the drawn mark fills the icon box."""
    box = im.getbbox()
    if box is None:
        raise ValueError(f"{name}: nothing was drawn")
    im = im.crop(box)
    side = max(im.size)
    im = im.resize((side, side), RESAMPLE)
    frame = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    frame.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
    outdir.mkdir(parents=True, exist_ok=True)
    frame.save(outdir / f"icon-{name}.png")


def gear(ink, size):
    """Motor / configuración: contour dentado + aro + núcleo, en el mismo trazo que el resto."""
    S, unit = size, size / 512
    im, d = canvas(S)
    c = S / 2
    r_out, r_in = 128 * unit, 92 * unit
    pts = []
    for k in range(8):
        base = k * 45
        for angle, radius in ((base - 17, r_in), (base - 9, r_out),
                              (base + 9, r_out), (base + 17, r_in)):
            a = math.radians(angle)
            pts.append((c + math.cos(a) * radius, c + math.sin(a) * radius))
    d.line(pts + [pts[0]], fill=ink, width=int(16 * unit), joint="curve")
    d.ellipse((c - 62 * unit, c - 62 * unit, c + 62 * unit, c + 62 * unit),
              outline=ink, width=int(16 * unit))
    return im


def server(ink, size):
    """Servidor / host."""
    S, unit = size, size / 512
    im, d = canvas(S)
    for i in range(3):
        y = 96 * unit + i * 96 * unit
        d.rounded_rectangle((136 * unit, y, 376 * unit, y + 74 * unit), int(12 * unit),
                            outline=ink, width=int(16 * unit), fill=PAPER)
        d.ellipse((164 * unit, y + 26 * unit, 186 * unit, y + 48 * unit), fill=ink)
        d.line((214 * unit, y + 37 * unit, 344 * unit, y + 37 * unit), fill=ink,
               width=int(10 * unit))
    return im


def nodes(ink, size):
    """Red / nodos."""
    S, unit = size, size / 512
    im, d = canvas(S)
    pts = [(256 * unit, 150 * unit), (150 * unit, 350 * unit), (362 * unit, 350 * unit)]
    for a in pts:
        for b in pts:
            if a != b:
                d.line((*a, *b), fill=ink, width=int(9 * unit))
    for x, y in pts:
        d.ellipse((x - 46 * unit, y - 46 * unit, x + 46 * unit, y + 46 * unit),
                  fill=PAPER, outline=ink, width=int(16 * unit))
    return im


def licence(ink, size):
    """Documento / licencia."""
    S, unit = size, size / 512
    im, d = canvas(S)
    d.rounded_rectangle((166 * unit, 96 * unit, 346 * unit, 396 * unit), int(14 * unit),
                        fill=PAPER, outline=ink, width=int(16 * unit))
    d.polygon([(286 * unit, 96 * unit), (346 * unit, 156 * unit), (286 * unit, 156 * unit)],
              fill=PAPER, outline=ink, width=int(16 * unit))
    for i in range(3):
        y = 210 * unit + i * 46 * unit
        d.line((196 * unit, y, (316 - i * 26) * unit, y), fill=ink, width=int(9 * unit))
    return im


def chart(ink, size):
    """Resultados / métricas."""
    S, unit = size, size / 512
    im, d = canvas(S)
    d.line((120 * unit, 400 * unit, 400 * unit, 400 * unit), fill=ink, width=int(14 * unit))
    d.line((120 * unit, 400 * unit, 120 * unit, 120 * unit), fill=ink, width=int(14 * unit))
    for i, h in enumerate((90, 150, 210, 250)):
        x = 160 * unit + i * 60 * unit
        d.rounded_rectangle((x, 400 * unit - h * unit, x + 34 * unit, 400 * unit),
                            int(6 * unit), fill=ink)
    return im


def clock(ink, size):
    """Tiempos / cronología."""
    S, unit = size, size / 512
    im, d = canvas(S)
    c, r = 256 * unit, 150 * unit
    d.ellipse((c - r, c - r, c + r, c + r), outline=ink, width=int(16 * unit))
    d.line((c, c - 84 * unit, c, c), fill=ink, width=int(14 * unit))
    d.line((c, c, c + 64 * unit, c + 40 * unit), fill=ink, width=int(14 * unit))
    return im


ICONS = {"gear": gear, "server": server, "nodes": nodes,
         "licence": licence, "chart": chart, "clock": clock}


def main() -> int:
    ap = argparse.ArgumentParser(description="Draw the deck icon set")
    ap.add_argument("outdir", nargs="?", default="assets")
    ap.add_argument("--color", choices=COLORS, default="lila")
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--only", default=None, help="comma separated subset")
    args = ap.parse_args()
    ink = COLORS[args.color]
    wanted = [n.strip() for n in args.only.split(",")] if args.only else list(ICONS)
    outdir = Path(args.outdir).expanduser()
    for name in wanted:
        if name not in ICONS:
            print(f"unknown icon {name!r}; available: {', '.join(ICONS)}")
            return 1
        save(ICONS[name](ink, args.size), name, outdir)
    print(f"{len(wanted)} icons in {outdir} ({args.color}, {args.size}px)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())