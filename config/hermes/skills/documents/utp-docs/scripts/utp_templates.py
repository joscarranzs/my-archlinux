#!/usr/bin/env python3
"""Official UTP PowerPoint templates: download, cache and introspection helpers.

The six official models (2023 redesign) ship as 16:9 files whose visual design
lives in picture backgrounds on the slide, the layout or the master. Everything
here works on those files as downloaded, so the generated decks inherit the
official artwork instead of a hand-drawn imitation.
"""

from __future__ import annotations

import io
import os
import urllib.request
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.oxml.ns import qn

BASE_URL = "https://utp.ac.pa/plantillas_utp/plantilla"
CACHE = Path(os.environ.get("UTP_TEMPLATE_CACHE", Path.home() / ".cache/utp-templates"))

USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

MODELS = (1, 2, 3, 4, 5, 6)
COLORS = ("lila", "vino")

# Brand accents sampled from the official artwork (see references/presentation-templates.md).
ACCENT = {
    "lila": "34006F",
    "vino": "51034F",
}
ACCENT_SOFT = {
    "lila": "42048A",
    "vino": "51034F",
}
GOLD = "E8D3A2"
LAVENDER = "F1ECFE"


def filename(model: int | str, color: str) -> str:
    if str(model) == "institucional":
        return "plantilla-institucional-2015.pptx"
    return f"plantilla-utp-modelo{int(model)}-{color}.pptx"


def template_path(model: int | str, color: str = "lila") -> Path:
    """Return a local path to the official template, downloading it once."""
    if color not in COLORS:
        raise ValueError(f"color must be one of {COLORS}")
    CACHE.mkdir(parents=True, exist_ok=True)
    dest = CACHE / filename(model, color)
    if not dest.exists() or dest.stat().st_size < 20_000:
        url = f"{BASE_URL}/{filename(model, color)}"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = resp.read()
        if len(data) < 20_000:
            raise RuntimeError(f"download looks truncated: {url}")
        dest.write_bytes(data)
    return dest


def load(model: int | str, color: str = "lila"):
    return Presentation(str(template_path(model, color)))


def content_index(prs) -> int:
    """Index of the first content slide (the cover is always slide 1)."""
    return 1 if len(prs.slides) > 1 else 0


def _text(shp) -> str:
    return shp.text_frame.text.strip() if shp.has_text_frame else ""


def cover_shapes(prs) -> dict:
    """Classify the three cover boxes: title, unit line and author line."""
    slide = prs.slides[0]
    title = unit = author = None
    boxes = list(slide.shapes)
    for shp in boxes:
        t = _text(shp)
        if "Título" in shp.name or "Titulo" in shp.name:
            title = shp
    text_boxes = [s for s in boxes if s.shape_type is not None and "TEXT_BOX" in str(s.shape_type)]
    placeholders = [s for s in boxes if s is not title]
    if text_boxes:
        unit = text_boxes[0]
    for shp in placeholders:
        if shp is not unit:
            author = shp if author is None else author
    # keep the lowest remaining box as the author/subtitle line
    cands = [s for s in placeholders if s is not unit]
    if cands:
        author = max(cands, key=lambda s: s.top)
    return {"title": title, "unit": unit, "author": author}


def content_shapes(prs) -> dict:
    """Title box and body box of a content slide, in EMU."""
    slide = prs.slides[content_index(prs)]
    title = body = None
    for shp in slide.shapes:
        if "Título" in shp.name or "Titulo" in shp.name:
            title = shp
        elif shp.has_text_frame and "contenido" in shp.name.lower():
            body = shp
    if title is None:
        title = max(
            (s for s in slide.shapes if s.has_text_frame),
            key=lambda s: s.top,
            default=None,
        )
    if body is None:
        t = title or slide.shapes[0]
        from pptx.util import Emu

        body = type("Box", (), {
            "left": t.left,
            "top": Emu(int(t.top + t.height)),
            "width": t.width,
            "height": Emu(int(prs.slide_height - (t.top + t.height) - Emu(457200))),
        })()
    return {"title": title, "body": body, "slide": slide}


def background_blob(slide) -> bytes | None:
    """Background picture of a slide, resolved through slide -> layout -> master."""
    chain = [
        (slide._element, slide.part),
        (slide.slide_layout._element, slide.slide_layout.part),
        (slide.slide_layout.slide_master._element, slide.slide_layout.slide_master.part),
    ]
    for el, part in chain:
        for bg in el.iter(qn("p:bg")):
            for blip in bg.iter(qn("a:blip")):
                rid = blip.get(qn("r:embed"))
                if rid and rid in part.rels:
                    return part.rels[rid].target_part.blob
    return None


def body_is_dark(prs) -> bool:
    """True when the content area of the content slide is dark (use white text)."""
    blob = background_blob(prs.slides[content_index(prs)])
    if not blob:
        return False
    im = Image.open(io.BytesIO(blob)).convert("RGB")
    w, h = im.size
    box = im.crop((int(w * 0.07), int(h * 0.25), int(w * 0.92), int(h * 0.75)))
    px = list(box.get_flattened_data()) if hasattr(box, "get_flattened_data") else list(box.getdata())
    lum = sum(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in px) / len(px)
    return lum < 140


def title_color(prs) -> str | None:
    for shp in prs.slides[content_index(prs)].shapes:
        if ("Título" in shp.name or "Titulo" in shp.name) and shp.has_text_frame:
            for para in shp.text_frame.paragraphs:
                for run in para.runs:
                    try:
                        if run.font.color and run.font.color.type == 1:
                            return str(run.font.color.rgb)
                    except Exception:
                        pass
    return None


if __name__ == "__main__":
    for model in MODELS:
        for color in COLORS:
            p = template_path(model, color)
            prs = load(model, color)
            print(f"{model}-{color:<4} {p.stat().st_size // 1024:>4} KB  "
                  f"{len(prs.slides)} slides  dark_body={body_is_dark(prs)}  "
                  f"title_color={title_color(prs)}")
    print(template_path("institucional", "lila"))
