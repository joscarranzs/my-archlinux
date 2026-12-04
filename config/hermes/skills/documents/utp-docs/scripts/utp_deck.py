#!/usr/bin/env python3
"""Build a UTP-branded deck from a JSON or Markdown spec.

The deck is grown out of the official template file, so every slide keeps the
official artwork (background picture, master, layout) instead of an imitation.
Content slides are cloned from the template's own content slide, which is the
only reliable way to carry the design when it lives on the master or layout.

Usage:
    python3 utp_deck.py spec.json -o out.pptx
    python3 utp_deck.py spec.md   -o out.pptx

Spec (JSON):
    {
      "model": 1, "color": "lila",
      "cover": {"unit": "Facultad de ...", "title": "...",
                "author": "Nombre", "date": "Diciembre de 2026"},
      "slides": [
        {"kind": "section", "title": "Marco de referencia", "subtitle": "..."},
        {"kind": "bullets", "title": "...", "bullets": ["...", {"t": "...", "level": 1}]},
        {"kind": "twocol", "title": "...", "left": ["..."], "right": ["..."]},
        {"kind": "image", "title": "...", "path": "fig.png", "caption": "..."},
        {"kind": "stats", "title": "...", "items": [{"value": "30 %", "label": "..."}]},
        {"kind": "closing", "title": "Gracias", "lines": ["nombre@utp.ac.pa"]}
      ]
    }
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
import tempfile
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

sys.path.insert(0, str(Path(__file__).parent))

import utp_templates as T
import utp_fit

EMU_PT = 12700.0
FONT = "Calibri"
DARK_TEXT = "000000"


# --------------------------------------------------------------------------- #
# package surgery
# --------------------------------------------------------------------------- #
def clone_slide(prs, src):
    """Deep-copy a slide (shape tree, background and image rels) into prs."""
    new = prs.slides.add_slide(src.slide_layout)
    sp_tree = new.shapes._spTree
    for shp in list(new.shapes):
        shp._element.getparent().remove(shp._element)
    for el in src.shapes._spTree.iterchildren():
        if el.tag in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
            continue
        sp_tree.append(copy.deepcopy(el))

    src_bg = src._element.cSld.find(qn("p:bg"))
    if src_bg is not None:
        bg_copy = copy.deepcopy(src_bg)
        remap = {}
        for blip in bg_copy.iter(qn("a:blip")):
            rid = blip.get(qn("r:embed"))
            if rid and rid in src.part.rels:
                rel = src.part.rels[rid]
                new_rid = new.part.relate_to(rel.target_part, rel.reltype)
                remap[rid] = new_rid
        for blip in bg_copy.iter(qn("a:blip")):
            rid = blip.get(qn("r:embed"))
            if rid in remap:
                blip.set(qn("r:embed"), remap[rid])
        new._element.cSld.insert(0, bg_copy)

    for rid, rel in src.part.rels.items():
        if "image" in rel.reltype:
            new.part.relate_to(rel.target_part, rel.reltype)
    return new


def drop_slide(prs, index: int) -> None:
    sld_id_lst = prs.slides._sldIdLst
    entry = sld_id_lst[index]
    r_id = entry.get(qn("r:id"))
    prs.part.drop_rel(r_id)
    sld_id_lst.remove(entry)


def clean_clone(slide) -> None:
    """Drop the template's sample text boxes (title is kept and rewritten)."""
    for shp in list(slide.shapes):
        name = shp.name.lower()
        text = shp.text_frame.text.strip().lower() if shp.has_text_frame else ""
        is_title = "título" in name or "titulo" in name
        if is_title:
            continue
        if "marcador" in name or "contenido" in name or text.startswith("lorem"):
            shp._element.getparent().remove(shp._element)


def find(prs, name_contains: str, slide_idx: int | None = None):
    idx = T.content_index(prs) if slide_idx is None else slide_idx
    for shp in prs.slides[idx].shapes:
        if name_contains.lower() in shp.name.lower():
            return shp
    return None


# --------------------------------------------------------------------------- #
# text helpers
# --------------------------------------------------------------------------- #
def rewrite(shape, lines, size=None, color=None, bold=None, align=None, font=FONT):
    """Replace all text of a shape, keeping the first run's formatting."""
    tf = shape.text_frame
    first_p = tf.paragraphs[0]
    proto_run = first_p.runs[0] if first_p.runs else None
    for p in list(tf.paragraphs)[1:]:
        p._p.getparent().remove(p._p)
    for run in list(first_p.runs)[1:]:
        run._r.getparent().remove(run._r)
    if proto_run is None:
        proto_run = first_p.add_run()
        proto_run.text = ""
    proto_run.text = lines[0]
    for extra in lines[1:]:
        new_p = copy.deepcopy(first_p._p)
        first_p._p.addnext(new_p)
        from pptx.text.text import _Paragraph

        para = _Paragraph(new_p, tf)
        for run in list(para.runs)[1:]:
            run._r.getparent().remove(run._r)
        para.runs[0].text = extra
    for p in tf.paragraphs:
        if size:
            for r in p.runs:
                r.font.size = Pt(size)
        if color:
            for r in p.runs:
                r.font.color.rgb = RGBColor.from_string(color)
        if bold is not None:
            for r in p.runs:
                r.font.bold = bold
        if align is not None:
            p.alignment = align
        if font:
            for r in p.runs:
                r.font.name = font


def add_textbox(slide, left, top, width, height, wrap=True):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = wrap
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    return box


def write_bullets(box, items, size, color, space_after=6):
    """items: list of (text, level). Clears the frame first."""
    tf = box.text_frame
    tf.clear()
    for i, (text, level) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.level = level
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = text
        run.font.size = Pt(size)
        run.font.name = FONT
        run.font.color.rgb = RGBColor.from_string(color)
        pPr = p._p.get_or_add_pPr()
        # the body box starts at 0.94 in and the title at 1.13: hang the marker so the
        # first line of text sits under the title instead of 0.19 in to its left
        hang = Inches(0.19)
        if level:
            pPr.set("marL", str(int(Emu(Inches(0.42)).emu * level + hang)))
            pPr.set("indent", str(int(-Emu(Inches(0.22)).emu)))
            bu = pPr.makeelement(qn("a:buChar"), {"char": "–"})
            pPr.append(bu)
        else:
            pPr.set("marL", str(int(hang)))
            pPr.set("indent", str(int(-hang)))
            bu = pPr.makeelement(qn("a:buChar"), {"char": "•"})
            pPr.append(bu)
    tf._txBody.find(qn("a:bodyPr")).set("anchor", "t")


def normalize(items):
    out = []
    for it in items or []:
        if isinstance(it, str):
            out.append((it, 0))
        else:
            out.append((str(it.get("t", "")), int(it.get("level", 0))))
    return out


# --------------------------------------------------------------------------- #
# slide builders
# --------------------------------------------------------------------------- #
def _spaced(run, spacing_pt: float) -> None:
    """Letter-spacing for small caps labels (spc is in 1/100 pt)."""
    run._r.get_or_add_rPr().set("spc", str(int(spacing_pt * 100)))


def add_lines(slide, block):
    """Free-positioned block of individually styled lines (cover metadata)."""
    box = add_textbox(slide, Inches(block.get("left", 0.73)), Inches(block["top"]),
                      Inches(block.get("width", 11.86)), Inches(block.get("height", 0.3)))
    tf = box.text_frame
    align = {"center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}.get(block.get("align"), PP_ALIGN.LEFT)
    for i, line in enumerate(block.get("lines") or []):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line.get("line_spacing", 1.0)
        if line.get("space_before"):
            p.space_before = Pt(line["space_before"])
        run = p.add_run()
        run.text = line.get("text", "")
        run.font.size = Pt(line.get("size", 14))
        run.font.bold = bool(line.get("bold", False))
        run.font.name = FONT
        run.font.color.rgb = RGBColor.from_string(line.get("color", DARK_TEXT))
        if line.get("spacing"):
            _spaced(run, line["spacing"])
    return box


def resolve_scheme_colors(shape, default=None):
    """Turn schemeClr runs into explicit RGB.

    Some renderers do not resolve `bg1` inside a slide, so a title that should be
    white on the cover band can come out invisible. PowerPoint and the preview
    agree on the explicit value, so pin it.
    """
    from pptx.oxml.ns import qn as _qn

    mapping = {"bg1": "FFFFFF", "lt1": "FFFFFF", "tx1": "000000", "dk1": "000000"}
    for run in shape.text_frame.paragraphs:
        for r in run.runs:
            rPr = r._r.find(_qn("a:rPr"))
            if rPr is None:
                continue
            fill = rPr.find(_qn("a:solidFill"))
            if fill is None:
                continue
            scheme = fill.find(_qn("a:schemeClr"))
            if scheme is None:
                continue
            value = mapping.get(scheme.get("val"), default)
            if value:
                r.font.color.rgb = RGBColor.from_string(value)


def build_cover(prs, cover):
    shapes = T.cover_shapes(prs)
    align = {"center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}.get(cover.get("align"), None)
    if shapes["title"] is not None and cover.get("title"):
        rewrite(shapes["title"], cover["title"].split("\n"), bold=True, align=align)
        resolve_scheme_colors(shapes["title"], default=cover.get("title_color", "FFFFFF"))
    if shapes["unit"] is not None:
        if cover.get("unit"):
            rewrite(shapes["unit"], [cover["unit"]], align=align)
            resolve_scheme_colors(shapes["unit"], default="000000")
        elif "unit" in cover:              # explicit null: the block carries that text
            shapes["unit"]._element.getparent().remove(shapes["unit"]._element)
    for block in cover.get("blocks") or []:
        add_lines(prs.slides[0], block)
    if shapes["author"] is not None and cover.get("author"):
        box = shapes["author"]
        room = (prs.slide_height - box.top - Inches(0.12)) / EMU_PT
        date = cover.get("date")
        need = cover.get("author_size", 18) * 1.25 + cover.get("date_size", 12) * 1.25
        if date and room >= need:          # enough for two lines
            rewrite(box, [cover["author"], date], align=align)
            for run in box.text_frame.paragraphs[0].runs:
                run.font.size = Pt(cover.get("author_size", 18))
            for run in box.text_frame.paragraphs[-1].runs:
                run.font.size = Pt(cover.get("date_size", 12))
        elif date:                         # bottom-anchored narrow cover: date out
            rewrite(box, [cover["author"]], align=align)
        else:
            rewrite(box, [cover["author"]], align=align)
        resolve_scheme_colors(box, default="000000")
        box.height = int(min(Inches(0.85).pt, room) * EMU_PT)
    if align == PP_ALIGN.CENTER:
        # both cover lines must be centred on the slide, not on the template box
        margin = Inches(0.6)
        for key in ("title", "author"):
            shp = shapes[key]
            if shp is not None:
                shp.left = margin
                shp.width = prs.slide_width - 2 * margin
    if shapes["title"] is not None:
        # the template box is 0.55 in, too tight once the title wraps
        limit = prs.slide_height - shapes["title"].top - Inches(0.15)
        lines = len(cover.get("title", "").split("\n"))
        shapes["title"].height = min(Inches(0.62 if lines == 1 else 1.25), limit)


def build_bullets(prs, proto, spec):
    geo = T.content_shapes(prs)
    slide = clone_slide(prs, proto)
    clean_clone(slide)
    dark = T.body_is_dark(prs)
    color = "FFFFFF" if dark else DARK_TEXT
    title = [s for s in slide.shapes if "Título" in s.name or "Titulo" in s.name]
    if title and spec.get("title"):
        rewrite(title[0], [spec["title"]])
    items = normalize(spec.get("bullets"))
    body_w = geo["body"].width / EMU_PT
    body_h = geo["body"].height / EMU_PT
    size, fits = utp_fit.fit(items, FONT, body_w - 6, body_h, start_pt=24, min_pt=14)
    box = add_textbox(slide, geo["body"].left, geo["body"].top, geo["body"].width, geo["body"].height)
    write_bullets(box, items, size, color)
    return {"kind": "bullets", "size": size, "fits": fits}


def build_twocol(prs, proto, spec):
    geo = T.content_shapes(prs)
    slide = clone_slide(prs, proto)
    clean_clone(slide)
    dark = T.body_is_dark(prs)
    color = "FFFFFF" if dark else DARK_TEXT
    title = [s for s in slide.shapes if "Título" in s.name or "Titulo" in s.name]
    if title and spec.get("title"):
        rewrite(title[0], [spec["title"]])
    left_items = normalize(spec.get("left"))
    right_items = normalize(spec.get("right"))
    gap = Emu(Inches(0.35))
    col_w = int((geo["body"].width - gap) / 2)
    h_pt = geo["body"].height / EMU_PT
    sizes = []
    for i, items in enumerate((left_items, right_items)):
        left = geo["body"].left + i * (col_w + gap)
        size, fits = utp_fit.fit(items, FONT, col_w / EMU_PT - 6, h_pt, start_pt=22, min_pt=13)
        box = add_textbox(slide, left, geo["body"].top, col_w, geo["body"].height)
        write_bullets(box, items, size, color)
        sizes.append((size, fits))
    return {"kind": "twocol", "sizes": sizes}


def build_image(prs, proto, spec):
    geo = T.content_shapes(prs)
    slide = clone_slide(prs, proto)
    clean_clone(slide)
    dark = T.body_is_dark(prs)
    title = [s for s in slide.shapes if "Título" in s.name or "Titulo" in s.name]
    if title and spec.get("title"):
        rewrite(title[0], [spec["title"]])
    cap_h = Emu(Inches(0.45)) if spec.get("caption") else Emu(0)
    area_l, area_t = geo["body"].left, geo["body"].top
    area_w, area_h = geo["body"].width, int(geo["body"].height - cap_h)
    path = Path(spec["path"]).expanduser()
    if not path.is_absolute() and spec.get("_base"):
        path = Path(spec["_base"]) / path
    if not path.exists():
        raise SystemExit(f"image not found: {path}")
    from PIL import Image

    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(area_w / iw, area_h / ih)
    w, h = int(iw * scale), int(ih * scale)
    left = int(area_l + (area_w - w) / 2)
    top = int(area_t + (area_h - h) / 2)
    slide.shapes.add_picture(str(path), Emu(left), Emu(top), Emu(w), Emu(h))
    if spec.get("caption"):
        box = add_textbox(slide, area_l, int(area_t + area_h + Inches(0.06)), area_w, cap_h)
        p = box.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = spec["caption"]
        run.font.size = Pt(14)
        run.font.italic = True
        run.font.name = FONT
        run.font.color.rgb = RGBColor.from_string("FFFFFF" if dark else "404040")
    return {"kind": "image", "picture": [left, top, w, h]}


def build_stats(prs, proto, spec):
    geo = T.content_shapes(prs)
    slide = clone_slide(prs, proto)
    clean_clone(slide)
    dark = T.body_is_dark(prs)
    title = [s for s in slide.shapes if "Título" in s.name or "Titulo" in s.name]
    if title and spec.get("title"):
        rewrite(title[0], [spec["title"]])
    items = spec.get("items") or []
    n = max(1, min(len(items), 3))
    gap = Emu(Inches(0.3))
    col_w = int((geo["body"].width - gap * (n - 1)) / n)
    accent = T.GOLD if dark else T.ACCENT.get(spec.get("_color", "lila"), "34006F")
    for i, item in enumerate(items[:n]):
        left = geo["body"].left + i * (col_w + gap)
        box = add_textbox(slide, left, geo["body"].top, col_w, int(geo["body"].height * 0.55))
        p = box.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = str(item.get("value", ""))
        r.font.size = Pt(54)
        r.font.bold = True
        r.font.name = FONT
        r.font.color.rgb = RGBColor.from_string(accent)
        lbl = add_textbox(slide, left, int(geo["body"].top + geo["body"].height * 0.55), col_w,
                          int(geo["body"].height * 0.35))
        lp = lbl.text_frame.paragraphs[0]
        lp.alignment = PP_ALIGN.CENTER
        lr = lp.add_run()
        lr.text = str(item.get("label", ""))
        lr.font.size = Pt(15)
        lr.font.name = FONT
        lr.font.color.rgb = RGBColor.from_string("FFFFFF" if dark else "404040")
    return {"kind": "stats", "count": n}


_CROP_DIR: Path | None = None
_CROPS: dict[tuple, Path] = {}


def _cover_crop(path: Path, box_w: int, box_h: int) -> Path:
    """Centre-crop an image to the box's aspect ratio, cached per process."""
    global _CROP_DIR
    from PIL import Image

    key = (str(path), int(box_w), int(box_h))
    if key in _CROPS:
        return _CROPS[key]
    if _CROP_DIR is None:
        _CROP_DIR = Path(tempfile.mkdtemp(prefix="utp-deck-"))
    target = box_w / box_h
    with Image.open(path) as im:
        w, h = im.size
        if w / h > target:
            new_w = int(h * target)
            box = ((w - new_w) // 2, 0, (w - new_w) // 2 + new_w, h)
        else:
            new_h = int(w / target)
            box = (0, (h - new_h) // 2, w, (h - new_h) // 2 + new_h)
        out = _CROP_DIR / (path.stem + f"-{box_w}x{box_h}.png")
        im.crop(box).save(out)
    _CROPS[key] = out
    return out


def _card(slide, left, top, width, height, card, accent, dark=False):
    rect = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    rect.adjustments[0] = 0.05
    rect.fill.solid()
    rect.fill.fore_color.rgb = RGBColor.from_string("2A0B48" if dark else "FFFFFF")
    rect.line.color.rgb = RGBColor.from_string("4B2A6B" if dark else "DCCFF0")
    rect.line.width = Pt(0.75)
    rect.shadow.inherit = False
    rect.text_frame.text = ""
    pad = Inches(card.get("pad", 0.2))
    box_l, box_t = left + pad, top + pad
    box_w, box_h = width - 2 * pad, height - 2 * pad
    icon = card.get("_icon")
    if icon:
        size = Inches(card.get("icon_size", 0.52))
        slide.shapes.add_picture(str(icon), left + int((width - size) / 2),
                                 top + int(pad * 0.8), size, size)
        box_t = int(top + pad + size + Inches(0.10))
        box_h = int(top + height - pad - box_t)
    box = add_textbox(slide, box_l, box_t, box_w, max(box_h, Inches(0.3)))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    rows = []
    if card.get("kicker"):
        rows.append((card["kicker"], "kicker"))
    if card.get("lines"):
        rows += [(line, "title" if i == 0 else "text") for i, line in enumerate(card["lines"])]
    else:
        rows += [(card.get("title", ""), "title"), (card.get("text", ""), "text")]
    first = True
    for text, style in rows:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = PP_ALIGN.CENTER
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", "0")
        pPr.set("indent", "0")
        p.space_after = Pt({"kicker": 4, "title": 6}.get(style, card.get("space_after") or 4))
        r = p.add_run()
        r.text = text
        r.font.name = FONT
        if style == "kicker":
            r.font.size = Pt(card.get("kicker_size", 8.5))
            r.font.bold = True
            r.font.color.rgb = RGBColor.from_string(card.get("kicker_color", "8C8C99"))
            if not text.strip().isdigit():
                _spaced(r, 1.8)
        else:
            r.font.size = Pt(card.get("title_size", 15) if style == "title" else card.get("text_size", 12.5))
            r.font.bold = style == "title"
            r.font.color.rgb = RGBColor.from_string(accent if style == "title" else ("E6DAF5" if dark else "404040"))
    return rect


def build_cards(prs, proto, spec):
    """Cards on the official artwork, with an optional picture column."""
    geo = T.content_shapes(prs)
    slide = clone_slide(prs, proto)
    clean_clone(slide)
    dark = T.body_is_dark(prs)
    accent = T.GOLD if dark else T.ACCENT.get(spec.get("_color", "lila"), "34006F")
    title = [s for s in slide.shapes if "Título" in s.name or "Titulo" in s.name]
    if title and spec.get("title"):
        rewrite(title[0], [spec["title"]])

    left, top = geo["body"].left, geo["body"].top
    width, height = geo["body"].width, geo["body"].height
    footer = spec.get("footer")
    foot_h = Inches(0.52) if footer else 0
    if footer:
        height -= foot_h + Inches(0.18)

    lead = spec.get("lead")
    if lead:
        lead_size = spec.get("lead_size", 15)
        # measure: a two-line lead on a 0.42 in box silently lands on the cards
        need_pt = utp_fit.block_height_sized([(lead, 0, lead_size)], FONT,
                                             width / EMU_PT - 4, space_after_pt=0)
        box_h = Inches(max(0.42, need_pt / EMU_PT + 0.10))
        lb = add_textbox(slide, left, top, width, box_h)
        lr = lb.text_frame.paragraphs[0].add_run()
        lr.text = lead
        lr.font.size = Pt(lead_size)
        lr.font.name = FONT
        lr.font.color.rgb = RGBColor.from_string("FFFFFF" if dark else "4A4A55")
        shift = int(box_h + Inches(0.16))
        if spec.get("lead_gap"):        # explicit override still wins
            shift = max(shift, int(Inches(spec["lead_gap"])))
        top += shift
        height -= shift

    cards = spec.get("cards") or []
    img_path = spec.get("image")
    if img_path:
        img_path = Path(img_path).expanduser()
        if not img_path.is_absolute() and spec.get("_base"):
            img_path = Path(spec["_base"]) / img_path
        img_w = Inches(spec.get("image_width", 5.1))
        cap_h = Inches(0.30) if spec.get("image_caption") else 0
        pic_h = int(height - cap_h)
        cropped = _cover_crop(img_path, int(img_w), pic_h)
        slide.shapes.add_picture(str(cropped), left, top, img_w, pic_h)
        if spec.get("image_caption"):
            cb = add_textbox(slide, left, top + pic_h + Inches(0.02), img_w, cap_h)
            cr = cb.text_frame.paragraphs[0].add_run()
            cr.text = spec["image_caption"]
            cr.font.size = Pt(10)
            cr.font.italic = True
            cr.font.name = FONT
            cr.font.color.rgb = RGBColor.from_string("8C8C99")
        left += img_w + Inches(0.36)
        width -= img_w + Inches(0.36)

    gap = Inches(spec.get("gap", 0.2))
    n = max(1, len(cards))
    for card in cards:
        icon = card.get("icon")
        if icon:
            ipath = Path(icon).expanduser()
            if not ipath.is_absolute() and spec.get("_base"):
                ipath = Path(spec["_base"]) / ipath
            card["_icon"] = ipath
    cols = max(1, min(int(spec.get("columns", 1)), n))
    rows = -(-n // cols)
    card_w = int((width - gap * (cols - 1)) / cols)
    card_h = int((height - gap * (rows - 1)) / rows)
    cap = Inches(spec.get("max_card_height", 2.10))
    if rows == 1 and card_h > cap:      # one row: panels taller than that look empty
        top += int((card_h - cap) / 2)
        card_h = int(cap)
    for i, card in enumerate(cards):
        c_left = left + (i % cols) * (card_w + gap)
        c_top = top + (i // cols) * (card_h + gap)
        _card(slide, c_left, c_top, card_w, card_h, card, accent, dark)

    if footer:
        fy = geo["body"].top + geo["body"].height - foot_h
        bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, geo["body"].left, fy,
                                     geo["body"].width, foot_h)
        bar.adjustments[0] = 0.12
        bar.fill.solid()
        bar.fill.fore_color.rgb = RGBColor.from_string("3E1D5E" if dark else "F1E9FB")
        bar.line.fill.background()
        bar.shadow.inherit = False
        bar.text_frame.text = ""
        fb = add_textbox(slide, geo["body"].left + Inches(0.28), fy + Inches(0.13),
                         geo["body"].width - Inches(0.56), foot_h - Inches(0.2))
        fr = fb.text_frame.paragraphs[0].add_run()
        fr.text = footer
        fr.font.size = Pt(spec.get("footer_size", 12))
        fr.font.name = FONT
        fr.font.color.rgb = RGBColor.from_string("E6DAF5" if dark else "3B1F5C")
    return {"kind": "cards", "count": n}


def build_gallery(prs, proto, spec):
    """Two or three pictures side by side, each with its own caption."""
    geo = T.content_shapes(prs)
    slide = clone_slide(prs, proto)
    clean_clone(slide)
    dark = T.body_is_dark(prs)
    title = [s for s in slide.shapes if "Título" in s.name or "Titulo" in s.name]
    if title and spec.get("title"):
        rewrite(title[0], [spec["title"]])

    images = spec.get("images") or []
    n = max(1, len(images))
    cols = max(1, min(int(spec.get("columns", n)), n))
    rows = -(-n // cols)
    gap = Inches(spec.get("gap", 0.25))
    left, top = geo["body"].left, geo["body"].top
    width, height = geo["body"].width, geo["body"].height
    note = spec.get("note")
    note_h = Inches(0.62) if note else 0
    if note:
        height -= note_h + Inches(0.14)
    cap_h = Inches(0.30) if any(i.get("caption") for i in images) else 0
    pic_w = int((width - gap * (cols - 1)) / cols)
    room = int((height - cap_h * rows - gap * (rows - 1)) / rows)

    from PIL import Image

    sizes = []
    for item in images:
        path = Path(item["path"]).expanduser()
        if not path.is_absolute() and spec.get("_base"):
            path = Path(spec["_base"]) / path
        with Image.open(path) as im:
            sizes.append((path, im.size))

    # Screenshots must not lose their borders, so each is scaled to fit (never cropped),
    # and all of them share one scale: two pictures at different scales read as two
    # different sizes even when the boxes match.
    scale = min((min(pic_w / iw, room / ih) for _, (iw, ih) in sizes), default=1.0)
    pic_h = max((int(ih * scale) for _, (_, ih) in sizes), default=room)
    slack = max(0, (room - pic_h) // 2)   # centre the block in what the row leaves
    for i, (path, (iw, ih)) in enumerate(sizes):
        x = left + (i % cols) * (pic_w + gap)
        y = top + (i // cols) * (pic_h + cap_h + gap) + slack
        w, h = int(iw * scale), int(ih * scale)
        slide.shapes.add_picture(str(path), x + (pic_w - w) // 2, y + (pic_h - h) // 2, w, h)
        caption = images[i].get("caption") if i < len(images) else None
        if caption:
            cb = add_textbox(slide, x, y + pic_h + Inches(0.05), pic_w, cap_h)
            cb.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
            cr = cb.text_frame.paragraphs[0].add_run()
            cr.text = caption
            cr.font.size = Pt(10.5)
            cr.font.italic = True
            cr.font.name = FONT
            cr.font.color.rgb = RGBColor.from_string("8C8C99")
    nb = None
    if note and spec.get("note_bar"):
        bar_h = Inches(spec.get("note_bar_height", 0.82))
        bar_top = geo["body"].top + geo["body"].height - bar_h
        bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, geo["body"].left, bar_top,
                                     geo["body"].width, bar_h)
        bar.adjustments[0] = 0.10
        bar.fill.solid()
        bar.fill.fore_color.rgb = RGBColor.from_string("F1E9FB")
        bar.line.fill.background()
        bar.shadow.inherit = False
        bar.text_frame.text = ""
        nb = add_textbox(slide, geo["body"].left + Inches(0.30), bar_top + Inches(0.14),
                         geo["body"].width - Inches(0.60), bar_h - Inches(0.24))
    elif note:
        note_top = top + pic_h + cap_h * rows + gap * (rows - 1) + Inches(0.22)
        nb = add_textbox(slide, left, note_top, width, note_h)
    if nb is not None:
        nb.text_frame.word_wrap = True
        nr = nb.text_frame.paragraphs[0].add_run()
        nr.text = note
        nr.font.size = Pt(spec.get("note_size", 11.5))
        nr.font.name = FONT
        nr.font.color.rgb = RGBColor.from_string("FFFFFF" if dark else "3B1F5C")
    return {"kind": "gallery", "count": n}


def build_table(prs, proto, spec):
    """Header band in brand colour, zebra rows, one line per row."""
    geo = T.content_shapes(prs)
    slide = clone_slide(prs, proto)
    clean_clone(slide)
    accent = T.ACCENT.get(spec.get("_color", "lila"), "34006F")
    title = [s for s in slide.shapes if "Título" in s.name or "Titulo" in s.name]
    if title and spec.get("title"):
        rewrite(title[0], [spec["title"]])

    headers = spec.get("headers") or []
    rows = spec.get("rows") or []
    note = spec.get("note")
    note_h = Inches(0.55) if note else 0
    top = geo["body"].top
    width = geo["body"].width
    head_h = Inches(spec.get("head_height", 0.40))
    if spec.get("row_height"):
        row_h = Inches(spec["row_height"])
    else:
        # fill the body instead of leaving half a slide of white under five rows
        room = geo["body"].height - note_h - head_h - Inches(0.30)
        row_h = int(min(Inches(0.55), room / max(1, len(rows))))
    table_h = int(head_h + row_h * len(rows))
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), geo["body"].left, top,
                                   width, table_h)
    tbl = shape.table
    fracs = spec.get("widths") or [1.0 / len(headers)] * len(headers)
    for i, f in enumerate(fracs):
        tbl.columns[i].width = int(width * f)
    tbl.rows[0].height = head_h
    for r in range(1, len(rows) + 1):
        tbl.rows[r].height = row_h
    for c, text in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor.from_string(accent)
        cell.margin_left = cell.margin_right = Inches(0.12)
        cell.margin_top = cell.margin_bottom = Inches(0.03)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = text
        r.font.size = Pt(spec.get("head_size", 11.5))
        r.font.bold = True
        r.font.name = FONT
        r.font.color.rgb = RGBColor.from_string("FFFFFF")
    for ri, row in enumerate(rows, start=1):
        for c, text in enumerate(row):
            cell = tbl.cell(ri, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string("F7F3FC" if ri % 2 else "FFFFFF")
            cell.margin_left = cell.margin_right = Inches(0.12)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run()
            r.text = str(text)
            r.font.size = Pt(spec.get("body_size", 11))
            r.font.name = FONT
            r.font.color.rgb = RGBColor.from_string("33006F" if c == 0 and spec.get("first_bold", True) else "2C2C33")
            r.font.bold = bool(c == 0 and spec.get("first_bold", True))
    if note:
        nb = add_textbox(slide, geo["body"].left, top + table_h + Inches(0.14), width, note_h)
        nb.text_frame.word_wrap = True
        nr = nb.text_frame.paragraphs[0].add_run()
        nr.text = note
        nr.font.size = Pt(spec.get("note_size", 11))
        nr.font.name = FONT
        nr.font.color.rgb = RGBColor.from_string("5A5A66")
    return {"kind": "table", "rows": len(rows)}


def build_refs(prs, proto, spec):
    """Numbered bibliography in two columns, one line of metadata per entry."""
    geo = T.content_shapes(prs)
    slide = clone_slide(prs, proto)
    clean_clone(slide)
    accent = T.ACCENT.get(spec.get("_color", "lila"), "34006F")
    title = [s for s in slide.shapes if "Título" in s.name or "Titulo" in s.name]
    if title and spec.get("title"):
        rewrite(title[0], [spec["title"]])

    items = spec.get("items") or []
    cols = max(1, int(spec.get("columns", 2)))
    gap = Inches(0.45)
    col_w = int((geo["body"].width - gap * (cols - 1)) / cols)
    per_col = -(-len(items) // cols)
    size = Pt(spec.get("size", 10.5))
    block_bottom = geo["body"].top
    for c in range(cols):
        chunk = items[c * per_col:(c + 1) * per_col]
        if not chunk:
            continue
        used = utp_fit.block_height_sized([(f"{c * per_col + i + 1}. {t}", 0, size.pt)
                                           for i, t in enumerate(chunk)], FONT,
                                          col_w / EMU_PT - 20,
                                          space_after_pt=spec.get("space_after", 9))
        block_bottom = max(block_bottom, int(geo["body"].top + used * EMU_PT))
        box = add_textbox(slide, geo["body"].left + c * (col_w + gap), geo["body"].top,
                          col_w, geo["body"].height)
        tf = box.text_frame
        tf.word_wrap = True
        for i, text in enumerate(chunk):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_after = Pt(spec.get("space_after", 9))
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(Inches(0.26))))
            pPr.set("indent", str(int(-Inches(0.26))))
            num = p.add_run()
            num.text = f"{c * per_col + i + 1}. "
            num.font.size = size
            num.font.bold = True
            num.font.name = FONT
            num.font.color.rgb = RGBColor.from_string(accent)
            r = p.add_run()
            r.text = text
            r.font.size = size
            r.font.name = FONT
            r.font.color.rgb = RGBColor.from_string("33333B")
    if spec.get("note"):
        note_top = min(block_bottom + Inches(0.30),
                       geo["body"].top + geo["body"].height - Inches(0.5))
        nb = add_textbox(slide, geo["body"].left, note_top, geo["body"].width, Inches(0.5))
        nb.text_frame.word_wrap = True
        nr = nb.text_frame.paragraphs[0].add_run()
        nr.text = spec["note"]
        nr.font.size = Pt(10.5)
        nr.font.italic = True
        nr.font.name = FONT
        nr.font.color.rgb = RGBColor.from_string("6B6B78")
    return {"kind": "refs", "count": len(items)}


def _full_bleed(prs, proto, spec, accent_color, title_lines, lines, title_pt=44, line_pt=20):
    slide = clone_slide(prs, proto)
    clean_clone(slide)
    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    rect.fill.solid()
    rect.fill.fore_color.rgb = RGBColor.from_string(accent_color)
    rect.line.fill.background()
    rect.shadow.inherit = False
    sp_tree = slide.shapes._spTree
    sp_tree.remove(rect._element)
    sp_tree.insert(2, rect._element)
    for shp in list(slide.shapes):
        if shp is not rect and ("Título" in shp.name or "Titulo" in shp.name
                                or "contenido" in shp.name.lower()):
            shp._element.getparent().remove(shp._element)
    box = add_textbox(slide, Inches(0.9), Inches(2.9), Inches(11.5), Inches(1.5))
    p = box.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = title_lines[0]
    r.font.size = Pt(title_pt)
    r.font.bold = True
    r.font.name = FONT
    r.font.color.rgb = RGBColor.from_string("FFFFFF")
    if len(title_lines) > 1:
        for extra in title_lines[1:]:
            np_ = box.text_frame.add_paragraph()
            rr = np_.add_run()
            rr.text = extra
            rr.font.size = Pt(title_pt)
            rr.font.bold = True
            rr.font.name = FONT
            rr.font.color.rgb = RGBColor.from_string("FFFFFF")
    if lines:
        sub = add_textbox(slide, Inches(0.9), Inches(4.5), Inches(11.5), Inches(1.2))
        for i, line in enumerate(lines):
            pp = sub.text_frame.paragraphs[0] if i == 0 else sub.text_frame.add_paragraph()
            run = pp.add_run()
            run.text = line
            run.font.size = Pt(line_pt)
            run.font.name = FONT
            run.font.color.rgb = RGBColor.from_string("F1ECFE")
    return slide


def build_section(prs, proto, spec, color):
    slide = _full_bleed(prs, proto, spec, T.ACCENT[color], [spec.get("title", "")],
                        [spec["subtitle"]] if spec.get("subtitle") else [])
    return {"kind": "section"}


def build_closing(prs, proto, spec, color, cover_unit=None):
    lines = list(spec.get("lines") or [])
    if cover_unit:
        lines.append(cover_unit)
    _full_bleed(prs, proto, spec, T.ACCENT[color], [spec.get("title", "Gracias")],
                lines, title_pt=52, line_pt=20)
    return {"kind": "closing"}


# --------------------------------------------------------------------------- #
# driver
# --------------------------------------------------------------------------- #
SAMPLE_META = {
    "title": "Informe de Becas Nacionales e Internacionales",
    "author": "ciditic",
}


def set_document_properties(prs, spec: dict) -> None:
    """Replace the template's sample metadata, which otherwise ships in the deck.

    The official files carry `title = Informe de Becas…` and `author = ciditic`.
    A delivered presentation that still carries them is the classic tell of a
    template that nobody opened, so the values fall back to the cover contents.
    """
    core = prs.core_properties
    cover = spec.get("cover") or {}
    meta = spec.get("meta") or {}
    core.title = meta.get("title") or cover.get("title") or ""
    core.author = meta.get("author") or cover.get("author") or ""
    core.subject = meta.get("subject") or ""
    core.keywords = meta.get("keywords") or ""
    core.last_modified_by = core.author
    core.comments = ""
    core.category = ""


def build(spec: dict, out: Path, base_dir: Path | None = None) -> list[dict]:
    model = spec.get("model", 1)
    color = spec.get("color", "lila")
    prs = T.load(model, color)
    proto = prs.slides[T.content_index(prs)]
    set_document_properties(prs, spec)
    original = len(prs.slides)
    extra = list(range(1, original))
    if spec.get("cover"):
        build_cover(prs, spec["cover"])
    report = []
    for slide_spec in spec.get("slides", []):
        kind = slide_spec.get("kind", "bullets")
        slide_spec["_color"] = color
        if base_dir is not None:
            slide_spec["_base"] = str(base_dir)
        if kind == "section":
            report.append(build_section(prs, proto, slide_spec, color))
        elif kind == "closing":
            report.append(build_closing(prs, proto, slide_spec, color,
                                        (spec.get("cover") or {}).get("unit")))
        elif kind == "image":
            report.append(build_image(prs, proto, slide_spec))
        elif kind == "cards":
            report.append(build_cards(prs, proto, slide_spec))
        elif kind == "gallery":
            report.append(build_gallery(prs, proto, slide_spec))
        elif kind == "table":
            report.append(build_table(prs, proto, slide_spec))
        elif kind == "refs":
            report.append(build_refs(prs, proto, slide_spec))
        elif kind == "stats":
            report.append(build_stats(prs, proto, slide_spec))
        elif kind == "twocol":
            report.append(build_twocol(prs, proto, slide_spec))
        else:
            report.append(build_bullets(prs, proto, slide_spec))
    for i in reversed(sorted(extra)):
        drop_slide(prs, i)
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
    return report


def load_spec(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".md", ".markdown"):
        import utp_md

        return utp_md.deck_spec(text)
    return json.loads(text)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build a deck on an official UTP template")
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", required=True)
    args = ap.parse_args()
    spec_path = Path(args.spec)
    spec = load_spec(spec_path)
    report = build(spec, Path(args.out), base_dir=spec_path.resolve().parent)
    print(f"written: {args.out}")
    for i, item in enumerate(report, 1):
        print(f"  slide {i + 1}: {item}")
    bad = [r for r in report if r.get("fits") is False or any(f is False for f in r.get("sizes", []))]
    if bad:
        print(f"WARNING: {len(bad)} slide(s) overflow even at the minimum size", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
