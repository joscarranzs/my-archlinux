#!/usr/bin/env python3
"""Render a PPTX to PNGs for visual QA without LibreOffice.

This host has no PowerPoint/LibreOffice, so decks cannot be rendered by the
office suite. Chromium can: every official UTP template is 13.333x7.5 in, which
at 96 dpi is exactly 1280x720 px, the native size of the background artwork.
So an absolutely positioned HTML twin of the slide (same coordinates in px, same
background picture) printed by headless Chromium is a faithful preview for
checking layout, contrast and overflow.

Usage:
    python3 utp_preview.py deck.pptx -o preview/
Exit code is 0 when the preview was produced; it is a QA aid, not a validator.
"""

from __future__ import annotations

import argparse
import base64
import html
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).parent))

import utp_templates as T

EMU_PX = 9525.0  # 1 px at 96 dpi

# Office default theme indirection used by the official templates (schemeClr).
SCHEME = {
    "bg1": "FFFFFF", "lt1": "FFFFFF", "tx1": "000000", "dk1": "000000",
    "bg2": "E7E6E6", "lt2": "E7E6E6", "tx2": "44546A", "dk2": "44546A",
    "accent1": "5B9BD5", "accent2": "ED7D31", "accent3": "A5A5A5",
    "accent4": "FFC000", "accent5": "4472C4", "accent6": "70AD47",
    "hlink": "0563C1", "folHlink": "954F72",
}


def _run_color(run) -> str | None:
    """Explicit RGB, or resolve a schemeClr (the covers use bg1 = white)."""
    rPr = run._r.find(qn("a:rPr"))
    if rPr is None:
        return None
    fill = rPr.find(qn("a:solidFill"))
    if fill is None:
        return None
    srgb = fill.find(qn("a:srgbClr"))
    if srgb is not None:
        return srgb.get("val")
    scheme = fill.find(qn("a:schemeClr"))
    if scheme is not None:
        return SCHEME.get(scheme.get("val"))
    return None


def _b64(blob: bytes, mime="image/jpeg") -> str:
    return f"data:{mime};base64,{base64.b64encode(blob).decode()}"


def _shape_html(shp) -> str:
    left = shp.left / EMU_PX
    top = shp.top / EMU_PX
    width = shp.width / EMU_PX
    height = shp.height / EMU_PX
    if shp.shape_type == MSO_SHAPE_TYPE.PICTURE:
        blob = shp.image.blob
        mime = shp.image.content_type
        return (f'<img class="abs" src="{_b64(blob, mime)}" '
                f'style="left:{left}px;top:{top}px;width:{width}px;height:{height}px">')
    if not shp.has_text_frame or not shp.text_frame.text.strip():
        if shp.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
            try:
                color = shp.fill.fore_color.rgb
                return (f'<div class="abs" style="left:{left}px;top:{top}px;width:{width}px;'
                        f'height:{height}px;background:#{color}"></div>')
            except Exception:
                return ""
        return ""
    tf = shp.text_frame
    anchor = "flex-start"
    bp = tf._txBody.find(qn("a:bodyPr"))
    if bp is not None and bp.get("anchor") == "ctr":
        anchor = "center"
    paras = []
    for p in tf.paragraphs:
        if not p.runs:
            continue
        sizes = [r.font.size.pt for r in p.runs if r.font.size]
        size = max(sizes) if sizes else 18
        colors = []
        for r in p.runs:
            try:
                if r.font.color and r.font.color.type == 1:
                    colors.append(str(r.font.color.rgb))
                    continue
            except Exception:
                pass
            resolved = _run_color(r)
            if resolved:
                colors.append(resolved)
        color = colors[0] if colors else "#000000"
        weight = "700" if any(r.font.bold for r in p.runs) else "400"
        style = "italic" if any(r.font.italic for r in p.runs) else "normal"
        align = {1: "left", 2: "center", 3: "right", 4: "justify", None: "left"}.get(
            int(p.alignment) if p.alignment is not None else None, "left")
        marker = ""
        pPr = p._p.find(qn("a:pPr"))
        if pPr is not None:
            bu = pPr.find(qn("a:buChar"))
            if bu is not None:
                marker = bu.get("char", "") + "  "
            if p.level:
                marker = "&nbsp;" * (4 * p.level) + (marker or "•  ")
        text = html.escape("".join(r.text for r in p.runs))
        paras.append(
            f'<div style="font-size:{size * 96 / 72:.1f}px;color:#{color};font-weight:{weight};'
            f'font-style:{style};text-align:{align};margin:0 0 {size * 96 / 72 * 0.35:.1f}px 0;'
            f'line-height:1.18">{marker}{text}</div>')
    return (f'<div class="abs txt" style="left:{left}px;top:{top}px;width:{width}px;'
            f'height:{height}px;justify-content:{anchor}">{"".join(paras)}</div>')


def render(pptx_path: Path, out_dir: Path) -> list[Path]:
    prs = Presentation(str(pptx_path))
    slides_html = []
    for i, slide in enumerate(prs.slides, 1):
        bg = T.background_blob(slide)
        bg_css = ""
        bg_tag = ""
        if bg:
            mime = "image/png" if bg[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
            bg_tag = (f'<img class="abs" src="{_b64(bg, mime)}" '
                      f'style="left:0;top:0;width:1280px;height:720px">')
        shapes = "".join(_shape_html(s) for s in slide.shapes)
        slides_html.append(f'<div class="slide">{bg_tag}{shapes}<div class="num">{i}</div></div>')
    doc = f"""<!doctype html><meta charset="utf-8">
<style>
 @page {{ size: 1280px 720px; margin: 0 }}
 html,body {{ margin:0; padding:0; font-family: Carlito, Calibri, sans-serif }}
 .slide {{ position:relative; width:1280px; height:720px; overflow:hidden; page-break-after:always }}
 .slide:last-of-type {{ page-break-after:auto }}
 .abs {{ position:absolute }}
 .txt {{ display:flex; flex-direction:column; box-sizing:border-box }}
 .num {{ position:absolute; right:8px; bottom:6px; font-size:11px; color:#9aa0a6 }}
</style>
{''.join(slides_html)}
"""
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "deck.html"
        html_path.write_text(doc, encoding="utf-8")
        pdf_path = out_dir / (pptx_path.stem + "-preview.pdf")
        chrome = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
        if not chrome:
            raise SystemExit("no chromium/chrome found; cannot build preview")
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
                        "--no-pdf-header-footer", "--virtual-time-budget=3000",
                        f"--print-to-pdf={pdf_path}", html_path.as_uri()],
                       check=True, capture_output=True, timeout=180)
        prefix = out_dir / "slide"
        subprocess.run(["pdftoppm", "-png", "-r", "96", str(pdf_path), str(prefix)],
                       check=True, capture_output=True, timeout=180)
    pngs = sorted(out_dir.glob("slide*.png"))
    return pngs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx")
    ap.add_argument("-o", "--out", default=None)
    args = ap.parse_args()
    src = Path(args.pptx)
    out = Path(args.out) if args.out else src.parent / (src.stem + "-preview")
    pngs = render(src, out)
    print(f"{len(pngs)} slide previews in {out}")
    for p in pngs:
        print(f"  {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
