#!/usr/bin/env python3
"""Check a generated UTP document or deck against the published format rules.

There is no Office suite on this host, so "it opens fine" is not a check. This
validator reads the artefact back and asserts the rules that actually get graded:
page geometry, allowed font, double spacing, roman/arabic pagination, caption
placement, abstract length, keyword order, slide bounds and overflow.

Usage:
    python3 utp_verify.py informe.docx [--faculty fisc]
    python3 utp_verify.py deck.pptx
Exit code: 0 all good, 1 errors, 2 warnings only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import utp_fit
import utp_templates as T

ALLOWED_FONTS = {"Times New Roman", "Arial", "Arial Narrow", "Courier New"}
MARGINS = {
    "fii": (1.5, 1.5, 1.0, 1.0), "fie": (1.5, 1.5, 1.0, 1.0),
    "fisc": (1.5, 1.5, 1.0, 1.0), "fim": (1.5, 1.5, 1.0, 1.0),
    "fic": (1.5, 1.0, 1.0, 1.0), "generico": (1.5, 1.5, 1.0, 1.0),
}
TEMPLATE_LEFTOVERS = ("lorem ipsum", "titulo de la diapositiva", "título de la diapositiva",
                      "haga clic", "click to add")
# The official files ship their own sample cover and author; delivering those is the
# tell of an untouched template.
SAMPLE_META = {"informe de becas nacionales e internacionales", "dirección de relaciones internacionales"}
SAMPLE_AUTHORS = {"ciditic"}


class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.notes: list[str] = []

    def error(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)

    def ok(self, msg):
        self.notes.append(msg)

    def dump(self, title):
        print(f"== {title}")
        for n in self.notes:
            print(f"  ok   {n}")
        for w in self.warnings:
            print(f"  warn {w}")
        for e in self.errors:
            print(f"  FAIL {e}")
        print(f"  -> {len(self.errors)} errors, {len(self.warnings)} warnings")
        return 0 if not self.errors else (2 if not self.warnings else 1)


# --------------------------------------------------------------------------- #
# DOCX
# --------------------------------------------------------------------------- #
def check_docx(path: Path, faculty: str | None) -> int:
    from docx import Document
    from docx.oxml.ns import qn

    rep = Report()
    doc = Document(str(path))
    sec = doc.sections[0]
    size = (round(sec.page_width.inches, 2), round(sec.page_height.inches, 2))
    if size != (8.5, 11.0):
        rep.error(f"page size {size} != (8.5, 11.0)")
    else:
        rep.ok("letter page 8.5 x 11 in")

    margins = (round(sec.left_margin.inches, 2), round(sec.top_margin.inches, 2),
               round(sec.right_margin.inches, 2), round(sec.bottom_margin.inches, 2))
    expected = MARGINS.get(faculty or "", None)
    if expected and margins != expected:
        rep.error(f"margins {margins} != {expected} for faculty {faculty}")
    elif expected:
        rep.ok(f"margins L/T/R/B = {margins} (faculty {faculty})")
    else:
        rep.warn(f"margins {margins}; pass --faculty to verify them exactly")

    normal = doc.styles["Normal"]
    font = normal.font.name
    if font not in ALLOWED_FONTS:
        rep.error(f"Normal font {font!r} is not allowed by the UTP rules")
    else:
        rep.ok(f"font {font}")
    if not normal.font.size or round(normal.font.size.pt, 1) != 12.0:
        rep.error(f"Normal size {normal.font.size} != 12 pt")
    else:
        rep.ok("body size 12 pt")
    spacing = normal.paragraph_format.line_spacing
    if spacing not in (2.0, None) or (isinstance(spacing, float) and abs(spacing - 2.0) > 0.01):
        rep.warn(f"line spacing {spacing} (the rule is double spacing)")
    else:
        rep.ok("double spacing")

    # pagination
    first = doc.sections[0]._sectPr
    pg = first.find(qn("w:pgNumType"))
    fmt = pg.get(qn("w:fmt")) if pg is not None else None
    if fmt != "lowerRoman":
        rep.error(f"preliminary pages must use lowercase roman, found {fmt}")
    else:
        rep.ok("preliminary pages in lowercase roman")
    if first.find(qn("w:titlePg")) is None:
        rep.warn("cover does not suppress the page number (w:titlePg missing)")
    else:
        rep.ok("cover page number suppressed")
    body_formats = []
    for s in doc.sections[1:]:
        p = s._sectPr.find(qn("w:pgNumType"))
        body_formats.append(p.get(qn("w:fmt")) if p is not None else None)
    if body_formats and all(f in ("decimal", None) for f in body_formats):
        rep.ok(f"body uses arabic numbering across {len(doc.sections)} sections")
    else:
        rep.error(f"body numbering formats: {body_formats}")

    xml = doc.element.xml
    for needed, label in (('TOC \\o "1-3"', "table of contents"),
                          ('TOC \\h \\z \\c "Figura"', "list of figures"),
                          ('TOC \\h \\z \\c "Tabla"', "list of tables")):
        if needed not in xml:
            rep.warn(f"{label} field missing")
        else:
            rep.ok(f"{label} field present")

    text = "\n".join(p.text for p in doc.paragraphs)
    low = text.lower()
    for leftover in TEMPLATE_LEFTOVERS:
        if leftover in low:
            rep.error(f"template placeholder text left in the document: {leftover!r}")

    # abstract
    m = re.search(r"RESUMEN\s*(.+?)(PALABRAS CLAVES|ABSTRACT|DEDICATORIA|$)", text, re.S)
    if m:
        words = len(m.group(1).split())
        if 200 <= words <= 250:
            rep.ok(f"abstract {words} words")
        else:
            rep.warn(f"abstract {words} words (the rule is 200-250)")
    else:
        rep.warn("no RESUMEN block found")

    m = re.search(r"Palabras claves:\s*(.+)", text)
    if m:
        kws = [k.strip() for k in m.group(1).split(",") if k.strip()]
        if 3 <= len(kws) <= 5:
            rep.ok(f"{len(kws)} keywords")
        else:
            rep.error(f"{len(kws)} keywords (the rule is 3 to 5)")
        if kws != sorted(kws, key=lambda k: k.lower()):
            rep.error("keywords are not in alphabetical order")
        bad = []
        if kws and not kws[0][:1].isupper():
            bad.append(f"first keyword must start with a capital: {kws[0]!r}")
        lowered_tail = [k for k in kws[1:] if k != k.lower()]
        if lowered_tail:
            bad.append(f"only the first keyword takes a capital: {lowered_tail}")
        if bad:
            rep.error("; ".join(bad))
        else:
            rep.ok("keyword capitalisation follows the template")
    else:
        rep.warn("no 'Palabras claves' line")

    # captions: figure below its picture, table above its table
    body = doc.element.body
    last_picture_seen = False
    fig_caption_ok = tab_caption_ok = None
    for child in body.iterchildren():
        tag = child.tag.split("}")[-1]
        if tag == "p":
            has_pic = child.findall(".//" + qn("a:blip")) or child.findall(".//" + qn("w:drawing"))
            text_p = "".join(child.itertext())
            if has_pic:
                last_picture_seen = True
            elif re.match(r"^\s*Figura \d+\.\d+:", text_p):
                if not last_picture_seen:
                    rep.error(f"figure caption without a figure above it: {text_p[:50]!r}")
                last_picture_seen = False
                fig_caption_ok = True
        elif tag == "tbl":
            prev = child.getprevious()
            prev_text = "".join(prev.itertext()) if prev is not None else ""
            if re.match(r"^\s*Tabla \d+\.\d+:", prev_text):
                tab_caption_ok = True
            else:
                rep.error("table without a caption paragraph immediately above it")
    if fig_caption_ok:
        rep.ok("figure captions sit below their figure")
    if tab_caption_ok:
        rep.ok("table captions sit above their table")

    # heading numbering continuity
    nums = [int(x) for x in re.findall(r"^(\d+)\.\d+\s", text, re.M)]
    if nums:
        jumps = [(a, b) for a, b in zip(nums, nums[1:]) if b - a > 1]
        if jumps:
            rep.warn(f"section numbering jumps: {jumps[:3]}")

    refs = re.search(r"REFERENCIAS BIBLIOGRÁFICAS(.*)$", text, re.S)
    if refs:
        entries = [l.strip() for l in refs.group(1).split("\n") if l.strip()]
        lowered = [e.lower() for e in entries]
        if lowered != sorted(lowered):
            rep.error("reference list is not in alphabetical order")
        else:
            rep.ok(f"{len(entries)} references, alphabetical")
    else:
        rep.warn("no REFERENCIAS BIBLIOGRÁFICAS section")

    return rep.dump(path.name)


# --------------------------------------------------------------------------- #
# PPTX
# --------------------------------------------------------------------------- #
def check_pptx(path: Path) -> int:
    from pptx import Presentation
    from pptx.util import Emu

    rep = Report()
    prs = Presentation(str(path))
    w_in, h_in = prs.slide_width / 914400, prs.slide_height / 914400
    if (round(w_in, 2), round(h_in, 2)) != (13.33, 7.5):
        rep.error(f"slide size {round(w_in, 2)}x{round(h_in, 2)} in, the 2023 templates are 13.33x7.5")
    else:
        rep.ok("16:9 slide size 13.33 x 7.5 in")

    if len(prs.slides) < 2:
        rep.warn("deck has fewer than 2 slides")

    core = prs.core_properties
    title = (core.title or "").strip()
    author = (core.author or "").strip()
    if title.lower() in SAMPLE_META or author.lower() in SAMPLE_AUTHORS:
        rep.error(f"document properties still carry the template sample "
                  f"(title={title!r}, author={author!r})")
    elif not title:
        rep.warn("deck has no title in its document properties")
    else:
        rep.ok(f"document properties: {title[:48]!r}")
    if not T.background_blob(prs.slides[0]):
        rep.warn("cover slide has no background picture from the official template")
    else:
        rep.ok("official background artwork present")

    for i, slide in enumerate(prs.slides, 1):
        texts = []
        small_blocks = 0
        for shp in slide.shapes:
            if shp.left is None:
                continue
            if shp.left < 0 or shp.top < 0 or shp.left + shp.width > prs.slide_width + Emu(1000) \
                    or shp.top + shp.height > prs.slide_height + Emu(1000):
                rep.warn(f"slide {i}: {shp.name!r} spills out of the slide")
            if shp.has_text_frame:
                t = shp.text_frame.text.strip()
                if t:
                    texts.append(t)
                    low = t.lower()
                    for leftover in TEMPLATE_LEFTOVERS:
                        if leftover in low:
                            rep.error(f"slide {i}: template placeholder text {leftover!r}")
                    body_w = shp.width / 12700
                    body_h = shp.height / 12700
                    sizes = [r.font.size.pt for p in shp.text_frame.paragraphs
                             for r in p.runs if r.font.size]
                    size = max(sizes) if sizes else 18
                    sized = []
                    for p in shp.text_frame.paragraphs:
                        if not p.text:
                            continue
                        psizes = [r.font.size.pt for r in p.runs if r.font.size]
                        sized.append((p.text, p.level or 0, max(psizes) if psizes else 18))
                    if sized:
                        need = utp_fit.block_height_sized(sized, "Calibri", body_w - 4,
                                                          space_after_pt=2)
                        bottom_in = shp.top / 914400 + need / 72
                        if bottom_in > h_in - 0.12:
                            rep.warn(f"slide {i}: {shp.name!r} spills off the slide "
                                     f"(ends at {bottom_in:.2f} in of {h_in:.2f})")
                        elif i > 1 and need > body_h * 1.15:
                            rep.warn(f"slide {i}: text overflows {shp.name!r} "
                                     f"({need:.0f} pt needed, {body_h:.0f} pt available)")
                    if size < 11.5 and len(t) > 90:
                        small_blocks += 1
        if small_blocks:
            rep.warn(f"slide {i}: {small_blocks} text block(s) under 11.5 pt — "
                     f"fine for cards and captions, unreadable as body copy")
        if not texts:
            rep.error(f"slide {i}: no text at all")
    rep.ok(f"{len(prs.slides)} slides checked")
    return rep.dump(path.name)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--faculty", default=None,
                    help="civil/electrica/industrial/mecanica/sistemas or fii/fic/fie/fisc/fim")
    args = ap.parse_args()
    path = Path(args.file)
    faculty = (args.faculty or "").lower()
    faculty = {"civil": "fic", "electrica": "fie", "eléctrica": "fie", "industrial": "fii",
               "mecanica": "fim", "mecánica": "fim", "sistemas": "fisc"}.get(faculty, faculty) or None
    if path.suffix.lower() == ".docx":
        return check_docx(path, faculty)
    if path.suffix.lower() == ".pptx":
        return check_pptx(path)
    print("only .docx and .pptx", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
