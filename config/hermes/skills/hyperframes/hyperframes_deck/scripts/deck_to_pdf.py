#!/usr/bin/env python3
"""Export an HTML slide deck to PDF with Chromium, one page per <section class="slide">.

Usage: python3 deck_to_pdf.py deck.html --out deck.pdf [--size 1280x720] [--notes notes.md]

Injects print CSS (16:9 page, no margins, page break per slide) into a temp copy, runs
`chromium --headless --print-to-pdf`, and verifies the page count with pdfinfo.
Exit codes: 0 ok, 1 export or page-count mismatch, 2 bad input. Stdlib only.
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SLIDE_RE = re.compile(r'<section[^>]*class=["\'][^"\']*\bslide\b', re.I)
PRINT_CSS = """
@page { size: %(w)spx %(h)spx; margin: 0; }
*, *::before, *::after { box-sizing: border-box; }
html, body { margin: 0; padding: 0; width: %(w)spx; }
.slide { width: %(w)spx; height: %(h)spx; position: relative; break-inside: avoid; }
.slide + .slide { break-before: page; page-break-before: always; }
@media print { .notes { display: none !important; } }
"""


def pages_of(pdf: Path):
    if not shutil.which("pdfinfo"):
        return None
    res = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=False)
    match = re.search(r"^Pages:\s+(\d+)", res.stdout, re.M)
    return int(match.group(1)) if match else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--notes")
    args = ap.parse_args()

    src = Path(args.html).expanduser()
    out = Path(args.out).expanduser().resolve()
    if not src.is_file():
        print(f"FAIL  {src}: no such file", file=sys.stderr)
        return 2
    try:
        width, height = (int(v) for v in args.size.lower().split("x"))
    except ValueError:
        print(f"FAIL  bad --size {args.size!r}, use WxH", file=sys.stderr)
        return 2

    text = src.read_text(encoding="utf-8", errors="replace")
    slides = len(SLIDE_RE.findall(text))
    if slides == 0:
        print("FAIL  no <section class=\"slide\"> found", file=sys.stderr)
        return 2

    css = PRINT_CSS % {"w": width, "h": height}
    stamped = text.replace("</head>", f"<style>{css}</style></head>", 1)
    if "</head>" not in text:
        stamped = f"<style>{css}</style>" + text

    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / src.name
        staged.write_text(stamped, encoding="utf-8")
        cmd = ["chromium", "--headless", "--disable-gpu", "--no-sandbox",
               f"--print-to-pdf={out}", "--no-pdf-header-footer",
               "--virtual-time-budget=5000", staged.as_uri()]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=180)
    if not out.is_file():
        print(f"FAIL  chromium produced no PDF (exit {res.returncode})", file=sys.stderr)
        print((res.stderr or "")[-400:], file=sys.stderr)
        return 1

    pages = pages_of(out)
    size_kb = out.stat().st_size // 1024
    print(f"pdf     {out}  {size_kb} KB  {slides} slide(s)  " + (f"{pages} page(s)" if pages else "page count unknown"))
    if pages is not None and pages != slides:
        print(f"FAIL  page count {pages} != {slides} slides: a break rule split or merged a slide. Content\n      that overflows inside a fixed-height slide does NOT change the count — inspect the page\n      images (pdftoppm) for that.")
        return 1

    if args.notes:
        notes = re.findall(r'<aside[^>]*class=["\'][^"\']*notes[^"\']*["\'][^>]*>(.*?)</aside>', text, re.I | re.S)
        if notes:
            body = "\n\n".join(f"## Slide {i}\n{re.sub(r'<[^>]+>', '', n).strip()}" for i, n in enumerate(notes, 1))
            Path(args.notes).write_text(body + "\n", encoding="utf-8")
            print(f"notes   {args.notes}  {len(notes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
