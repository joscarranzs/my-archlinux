#!/usr/bin/env python3
"""Check whether an HTML file can ship as a web page, not just as a composition.

Usage: python3 web_ready_check.py <file.html> [--json]

Blocks (exit 1): missing viewport meta, fixed stage size on html/body, body overflow hidden,
composition attributes on the page root, <img> without alt, empty links.
Warns only: no lang, no prefers-reduced-motion, absolute file:// references, CDN with no
integrity, no clamp() in a file with font sizes.
Exit codes: 0 ready, 1 blocking issues, 2 unreadable file. Stdlib only.
"""

import argparse
import json
import re
import sys
from pathlib import Path

FIXED_STAGE = re.compile(r"(?:html|body|#root|\*)[^{}]{0,40}\{[^{}]*(?:width|height)\s*:\s*(?:1920|1080|3840|2160)px", re.I)
IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
LINK_RE = re.compile(r"<a\b[^>]*href=(['\"])(.*?)\1[^>]*>(.*?)</a>", re.I | re.S)
COMPOSITION_RE = re.compile(r"data-composition-(?:id|duration|width|height)", re.I)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    path = Path(args.file).expanduser()
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print(f"FAIL  {path}: {exc}", file=sys.stderr)
        return 2

    blocks, warns = [], []
    low = text.lower()

    if '<meta name="viewport"' not in low:
        blocks.append("no viewport meta: the page will render at desktop width on phones")
    elif re.search(r'content=["\']?width=1920', low):
        blocks.append('viewport is pinned to width=1920: replace with width=device-width')

    stage = FIXED_STAGE.search(text)
    if stage:
        blocks.append(f"fixed stage size still on html/body: {stage.group(0)[:60]!r}")

    if re.search(r"body\s*\{[^}]*overflow\s*:\s*hidden", text, re.I):
        blocks.append("body has overflow:hidden: the page cannot scroll")

    if COMPOSITION_RE.search(text):
        blocks.append("data-composition-* on the page root: strip it, keep it only inside an embedded animation")

    for tag in IMG_RE.findall(text):
        if "alt=" not in tag.lower():
            blocks.append(f"img without alt: {tag[:70]!r}")
            break

    for quote, href, label in LINK_RE.findall(text):
        plain = re.sub(r"<[^>]+>", "", label).strip()
        if not plain and "aria-label" not in text:
            blocks.append(f"link with no text or aria-label: href={href!r}")
            break

    if not re.search(r"lang=[\"'][a-z]{2}", low):
        warns.append("<html> has no lang attribute")
    if "prefers-reduced-motion" not in low:
        warns.append("no prefers-reduced-motion rule for the animation")
    if "file://" in low:
        warns.append("absolute file:// reference: use relative paths")
    if re.search(r"font-size\s*:\s*\d+px", text) and "clamp(" not in low:
        warns.append("fixed px font sizes with no clamp(): typography will not scale")
    if re.search(r"src=[\"']https?://", text) and "integrity=" not in low:
        warns.append("external script/style without an integrity hash (pin the version instead)")

    result = {"file": str(path), "ready": not blocks, "blocks": blocks, "warnings": warns}
    if args.json:
        print(json.dumps(result, indent=2))
        return 1 if blocks else 0

    for item in blocks:
        print(f"BLOCK {item}")
    for item in warns:
        print(f"WARN  {item}")
    print(("OK    ready to ship" if not blocks else f"FAIL  {len(blocks)} blocking issue(s)") + f" — {path}")
    return 1 if blocks else 0


if __name__ == "__main__":
    raise SystemExit(main())
