#!/usr/bin/env python3
"""Build a UTP graduation document (DOCX) from a Markdown spec.

Format rules come from the faculty templates, not from taste:
  * Letter page, margins per faculty profile (see FACULTIES).
  * One allowed font for the whole document, 12 pt, double spaced, black.
  * Preliminary pages in lowercase roman, body in arabic starting at 1;
    cover and chapter-opening pages count but show no number.
  * Figure captions below the figure, table captions above the table,
    both numbered by chapter and followed by their source.
  * TOC / list of figures / list of tables as Word fields (F9 refreshes).

Usage:
    python3 utp_doc.py spec.md -o out/informe.docx
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ASSETS = Path(__file__).resolve().parent.parent / "assets"

FACULTIES = {
    # left, top, right, bottom (inches) as published by each faculty.
    "fii": {"name": "Facultad de Ingeniería Industrial", "m": (1.5, 1.5, 1.0, 1.0), "bind": "Amarillo"},
    "fic": {"name": "Facultad de Ingeniería Civil", "m": (1.5, 1.0, 1.0, 1.0), "bind": "Morado"},
    "fie": {"name": "Facultad de Ingeniería Eléctrica", "m": (1.5, 1.5, 1.0, 1.0), "bind": "Celeste"},
    "fisc": {"name": "Facultad de Ingeniería de Sistemas Computacionales", "m": (1.5, 1.5, 1.0, 1.0), "bind": "Verde"},
    "fim": {"name": "Facultad de Ingeniería Mecánica", "m": (1.5, 1.5, 1.0, 1.0), "bind": "Vino"},
    "generico": {"name": "Facultad de Ingeniería", "m": (1.5, 1.5, 1.0, 1.0), "bind": "—"},
}

ALLOWED_FONTS = ("Times New Roman", "Arial", "Arial Narrow", "Courier New")


# --------------------------------------------------------------------------- #
# spec parsing
# --------------------------------------------------------------------------- #
def parse_spec(text: str) -> tuple[dict, list[str]]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise SystemExit("spec must start with '---' front matter")
    meta: dict[str, str] = {}
    key = None
    buf: list[str] = []
    end = 1
    for i, line in enumerate(lines[1:], start=1):
        end = i
        if line.strip() == "---":
            break
        if key and (line.startswith("  ") or not line.strip()):
            buf.append(line.strip())
            continue
        if key:
            meta[key] = "\n".join(buf).strip()
            key, buf = None, []
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            k, v = k.strip(), v.strip()
            if v in ("|", ">"):
                key, buf = k, []
            else:
                meta[k] = v.strip('"\'')
    if key:
        meta[key] = "\n".join(buf).strip()
    return meta, lines[end + 1:]


# --------------------------------------------------------------------------- #
# low level docx helpers
# --------------------------------------------------------------------------- #
def set_font(doc, name: str):
    style = doc.styles["Normal"]
    style.font.name = name
    style.font.size = Pt(12)
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), name)
    pf = style.paragraph_format
    pf.line_spacing = 2.0
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)


def field(paragraph, instr: str):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    code = OxmlElement("w:instrText")
    code.set(qn("xml:space"), "preserve")
    code.text = instr
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "Actualice este campo con F9"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(code)
    run._r.append(sep)
    run._r.append(placeholder)
    run._r.append(end)
    return run


def page_number_footer(section):
    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.0
    field(p, "PAGE  \\* MERGEFORMAT")
    first = section.first_page_footer
    first.is_linked_to_previous = False
    for para in first.paragraphs:
        for run in list(para.runs):
            run._r.getparent().remove(run._r)


def numbering(section, fmt: str | None = None, start: int | None = None):
    sectPr = section._sectPr
    pg = sectPr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        sectPr.append(pg)
    if fmt:
        pg.set(qn("w:fmt"), fmt)
    if start is not None:
        pg.set(qn("w:start"), str(start))


def hide_first_page_number(section):
    sectPr = section._sectPr
    if sectPr.find(qn("w:titlePg")) is None:
        sectPr.append(OxmlElement("w:titlePg"))


def para(doc, text="", *, bold=False, italic=False, size=None, align=None,
         indent_first=None, space_after_line=False, keep_with_next=False, style=None):
    p = doc.add_paragraph(style=style)
    if text:
        run = p.add_run(text)
        run.bold = bold
        run.italic = italic
        if size:
            run.font.size = Pt(size)
    if align is not None:
        p.alignment = align
    if indent_first is not None:
        p.paragraph_format.first_line_indent = Inches(indent_first)
    if space_after_line:
        p.paragraph_format.space_after = Pt(12)
    if keep_with_next:
        p.paragraph_format.keep_with_next = True
    return p


# --------------------------------------------------------------------------- #
# document parts
# --------------------------------------------------------------------------- #
def cover(doc, meta: dict, faculty: dict):
    para(doc, "UNIVERSIDAD TECNOLÓGICA DE PANAMÁ", bold=True, size=16,
         align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, faculty["name"].upper(), bold=True, size=14, align=WD_ALIGN_PARAGRAPH.CENTER)
    if meta.get("campus"):
        para(doc, meta["campus"].upper(), size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
    if str(meta.get("logo", "true")).lower() != "false" and (ASSETS / "logo-utp.jpg").exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(ASSETS / "logo-utp.jpg"), width=Inches(1.15))
    para(doc, "")
    label = {
        "informe": "TRABAJO DE GRADUACIÓN",
        "anteproyecto": "ANTEPROYECTO DE TRABAJO DE GRADUACIÓN",
        "propuesta": "PROPUESTA DE TRABAJO DE GRADUACIÓN",
    }.get(meta.get("kind", "informe"), "TRABAJO DE GRADUACIÓN")
    modality = {
        "teorico": "(TEÓRICO)",
        "teorico-practico": "(TEÓRICO - PRÁCTICO)",
        "practica": "(PRÁCTICA PROFESIONAL)",
    }.get(meta.get("modality", "teorico-practico"), "(TEÓRICO - PRÁCTICO)")
    if meta.get("kind") != "propuesta":
        para(doc, f"{label} {modality}", bold=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
        para(doc, "PARA OPTAR POR EL TÍTULO DE", size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
        para(doc, meta.get("career", "LICENCIATURA EN INGENIERÍA").upper(), bold=True, size=12,
             align=WD_ALIGN_PARAGRAPH.CENTER)
    else:
        para(doc, f"PROPUESTA DE TRABAJO DE GRADUACIÓN {modality} PARA OPTAR POR EL TÍTULO DE",
             bold=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
        para(doc, meta.get("career", "LICENCIATURA EN INGENIERÍA").upper(), bold=True, size=12,
             align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, "")
    para(doc, "TÍTULO DEL TRABAJO:", bold=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, meta.get("title", "").upper(), bold=True, size=14, align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, "")
    para(doc, "PRESENTADO POR:", bold=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
    for student in meta.get("students", "").split(";"):
        if student.strip():
            para(doc, student.strip(), size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, "")
    para(doc, "PROFESOR (A) ASESOR (A):", bold=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, meta.get("advisor", ""), size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, "")
    month = meta.get("month") or ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO",
                                  "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"][date.today().month - 1]
    year = meta.get("year", str(date.today().year))
    para(doc, f"{meta.get('city', 'PANAMÁ').upper()}, {month.upper()} DE {year}",
         size=12, align=WD_ALIGN_PARAGRAPH.CENTER)


def roman_section(doc, faculty: dict):
    s = doc.sections[0]
    s.page_width, s.page_height = Inches(8.5), Inches(11)
    left, top, right, bottom = faculty["m"]
    s.left_margin, s.top_margin = Inches(left), Inches(top)
    s.right_margin, s.bottom_margin = Inches(right), Inches(bottom)
    s.header_distance, s.footer_distance = Inches(0.5), Inches(0.5)
    numbering(s, "lowerRoman", 1)
    hide_first_page_number(s)
    page_number_footer(s)
    return s


def body_section(doc, restart=False):
    s = doc.add_section(WD_SECTION.NEW_PAGE)
    hide_first_page_number(s)
    numbering(s, "decimal", 1 if restart else None)
    # header/footer distances are per section in OOXML
    s.header_distance, s.footer_distance = Inches(0.5), Inches(0.5)
    return s


def centred_block(doc, title: str, body: str, vertical=True):
    add_page_heading(doc, title, numbered=False)
    for chunk in [c for c in body.split("\n") if c.strip()]:
        para(doc, chunk.strip(), align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_first=0.5,
             space_after_line=True)


def add_page_heading(doc, text: str, numbered=False, page_break=False):
    if page_break:
        doc.add_page_break()
    p = para(doc, text.upper() if not numbered else text, bold=True, size=12,
             align=WD_ALIGN_PARAGRAPH.CENTER if not numbered else WD_ALIGN_PARAGRAPH.LEFT,
             keep_with_next=True)
    if not numbered:
        p.paragraph_format.space_after = Pt(12)
    return p


# --------------------------------------------------------------------------- #
# markdown body
# --------------------------------------------------------------------------- #
FIG_RE = re.compile(r"^!\s*figura\s+(.+?)\s*::\s*(.*)$", re.I)
TABLE_RE = re.compile(r"^\|\s*tabla\s+(.+?)\s*::\s*(.*)$", re.I)
EQ_RE = re.compile(r"^!!\s*ecuaci[oó]n\s+(.+?)\s*::\s*(.+)$", re.I)


class Builder:
    def __init__(self, doc, meta, faculty, base_dir):
        self.doc = doc
        self.meta = meta
        self.faculty = faculty
        self.base_dir = base_dir
        self.chapter = 0
        self.fig = 0
        self.tab = 0
        self.eq = 0
        self.stats = {"words": 0, "figures": 0, "tables": 0, "chapters": 0, "equations": 0}
        self.warnings: list[str] = []

    # -- helpers ---------------------------------------------------------- #
    def heading(self, level: int, text: str):
        if level == 1:
            self.chapter += 1
            self.fig = self.tab = self.eq = 0
            self.stats["chapters"] += 1
            sect = body_section(self.doc, restart=self.stats["chapters"] == 1)
            page_number_footer(sect)
            p = para(self.doc, text.upper(), bold=True, size=12, keep_with_next=True)
            p.paragraph_format.space_after = Pt(24)
            p.paragraph_format.page_break_before = False
            return
        style = f"Heading {level}"
        p = self.doc.add_paragraph(style=style if level > 1 else None)
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(12)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(12)
        p.paragraph_format.keep_with_next = True

    def figure(self, path: str, caption: str):
        if not path:
            return
        self.stats["figures"] += 1
        self.fig += 1
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        img = Path(path)
        if not img.is_absolute():
            img = self.base_dir / img
        if not img.exists():
            self.warnings.append(f"figura no encontrada: {img}")
            para(self.doc, f"[falta la imagen {img.name}]", align=WD_ALIGN_PARAGRAPH.CENTER)
        else:
            from PIL import Image

            with Image.open(img) as im:
                w_px, h_px = im.size
            max_w, max_h = 6.0, 6.5
            dpi = 96
            w_in = min(max_w, w_px / dpi)
            h_in = w_in * h_px / w_px
            if h_in > max_h:
                h_in = max_h
                w_in = h_in * w_px / h_px
            p.add_run().add_picture(str(img), width=Inches(w_in))
        cap = para(self.doc, "", align=WD_ALIGN_PARAGRAPH.CENTER)
        cap.paragraph_format.space_after = Pt(12)
        run = cap.add_run(f"Figura {self.chapter}.{self.fig}: {caption}")
        run.font.size = Pt(12)
        run.italic = True

    def table(self, caption: str, source: str, rows: list[list[str]]):
        self.stats["tables"] += 1
        self.tab += 1
        cap = para(self.doc, "", align=WD_ALIGN_PARAGRAPH.LEFT, keep_with_next=True)
        run = cap.add_run(f"Tabla {self.chapter}.{self.tab}: {caption}")
        run.font.size = Pt(12)
        if not rows:
            return
        cols = max(len(r) for r in rows)
        table = self.doc.add_table(rows=0, cols=cols)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = "Table Grid"
        for i, row in enumerate(rows):
            cells = table.add_row().cells
            for j in range(cols):
                text = row[j] if j < len(row) else ""
                cell_p = cells[j].paragraphs[0]
                cell_p.paragraph_format.line_spacing = 1.0
                cell_p.paragraph_format.space_after = Pt(0)
                cell_run = cell_p.add_run(text)
                cell_run.font.size = Pt(10)
                cell_run.bold = i == 0
        src = para(self.doc, "", align=WD_ALIGN_PARAGRAPH.LEFT)
        src.paragraph_format.space_after = Pt(12)
        r = src.add_run(source or "Fuente: Elaboración propia.")
        r.font.size = Pt(10)
        r.italic = True

    def equation(self, expr: str, number: str):
        self.stats["equations"] += 1
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.tab_stops.add_tab_stop(Inches(3.0), WD_TAB_ALIGNMENT.CENTER)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(6.0), WD_TAB_ALIGNMENT.RIGHT)
        run = p.add_run(f"\t{expr}\t(ecuación {number})")
        run.italic = True

    def bullet(self, text: str, level: int = 0):
        style = "List Bullet 2" if level else "List Bullet"
        p = self.doc.add_paragraph(style=style)
        p.add_run(text)
        p.paragraph_format.line_spacing = 2.0

    def numbered(self, text: str):
        p = self.doc.add_paragraph(style="List Number")
        p.add_run(text)
        p.paragraph_format.line_spacing = 2.0

    def paragraph(self, text: str):
        self.stats["words"] += len(text.split())
        para(self.doc, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
             indent_first=0.5, space_after_line=True)

    def render(self, lines: list[str]):
        table_buf: list[list[str]] = []
        pending: dict | None = None

        def flush_table():
            nonlocal table_buf, pending
            if pending:
                self.table(pending.get("caption", ""), pending.get("source", ""), table_buf)
            table_buf, pending = [], None

        for raw in lines:
            line = raw.rstrip()
            stripped = line.strip()
            if not stripped:
                flush_table()
                continue
            if stripped.startswith("|") and not TABLE_RE.match(stripped):
                cells = [c.strip() for c in stripped.strip("|").split("|")]
                if all(set(c) <= set("-: ") for c in cells):
                    continue
                table_buf.append(cells)
                continue
            m = TABLE_RE.match(stripped)
            if m:
                flush_table()
                pending = {"caption": m.group(1), "source": m.group(2)}
                continue
            flush_table()
            if stripped.startswith("#"):
                level = len(stripped) - len(stripped.lstrip("#"))
                self.heading(min(level, 3), stripped[level:].strip())
                continue
            m = FIG_RE.match(stripped)
            if m:
                self.figure(m.group(1), m.group(2))
                continue
            m = EQ_RE.match(stripped)
            if m:
                self.equation(m.group(1), m.group(2))
                continue
            m = re.match(r"^(\s*)-\s+(.*)$", line)
            if m:
                self.bullet(m.group(2), 1 if len(m.group(1)) >= 2 else 0)
                continue
            m = re.match(r"^\d+[.)]\s+(.*)$", stripped)
            if m:
                self.numbered(m.group(1))
                continue
            if stripped.lower().startswith(("bibliografía", "referencias bibliográficas")):
                continue
            self.paragraph(stripped)
        flush_table()


def references(doc, meta, base_dir):
    refs = [r.strip() for r in meta.get("references", "").split("\n") if r.strip()]
    if not refs:
        return
    body_section(doc)
    page_number_footer(doc.sections[-1])
    para(doc, "REFERENCIAS BIBLIOGRÁFICAS", bold=True, keep_with_next=True)
    para(doc, "", space_after_line=False)
    lowered = [r.lower() for r in refs]
    if lowered != sorted(lowered):
        print("WARNING: references are not alphabetical", file=sys.stderr)
    for ref in refs:
        p = para(doc, ref, align=WD_ALIGN_PARAGRAPH.LEFT)
        p.paragraph_format.left_indent = Inches(0.5)
        p.paragraph_format.first_line_indent = Inches(-0.5)
        p.paragraph_format.space_after = Pt(12)


# --------------------------------------------------------------------------- #
# driver
# --------------------------------------------------------------------------- #
def build(spec_path: Path, out: Path) -> dict:
    meta, body = parse_spec(spec_path.read_text(encoding="utf-8"))
    faculty_key = meta.get("faculty", "generico").lower()
    if faculty_key not in FACULTIES:
        raise SystemExit(f"unknown faculty {faculty_key!r}; choose from {', '.join(FACULTIES)}")
    faculty = FACULTIES[faculty_key]
    font = meta.get("font", "Times New Roman")
    if font not in ALLOWED_FONTS:
        raise SystemExit(f"font {font!r} is not allowed by the UTP rules: {ALLOWED_FONTS}")

    doc = Document()
    set_font(doc, font)
    roman_section(doc, faculty)
    cover(doc, meta, faculty)

    if meta.get("resumen"):
        add_page_heading(doc, "Resumen", page_break=True)
        for chunk in meta["resumen"].split("\n"):
            if chunk.strip():
                para(doc, chunk.strip(), align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_first=0.5)
        if meta.get("keywords"):
            kw = ", ".join(k.strip() for k in meta["keywords"].split(",") if k.strip())
            p = para(doc, "", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
            p.add_run("Palabras claves: ").bold = True
            p.add_run(kw)
    if meta.get("abstract"):
        add_page_heading(doc, "Abstract", page_break=True)
        para(doc, meta["abstract"], align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_first=0.5)
    for key, title in (("dedicatoria", "Dedicatoria"), ("agradecimiento", "Agradecimientos")):
        if meta.get(key):
            add_page_heading(doc, title, page_break=True)
            centred_block_body(doc, meta[key])

    add_page_heading(doc, "Índice general", page_break=True)
    field(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u')
    add_page_heading(doc, "Índice de figuras", page_break=True)
    field(doc.add_paragraph(), 'TOC \\h \\z \\c "Figura"')
    add_page_heading(doc, "Índice de tablas", page_break=True)
    field(doc.add_paragraph(), 'TOC \\h \\z \\c "Tabla"')

    if meta.get("introduccion"):
        add_page_heading(doc, "Introducción", page_break=True)
        for chunk in meta["introduccion"].split("\n"):
            if chunk.strip():
                para(doc, chunk.strip(), align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_first=0.5)

    builder = Builder(doc, meta, faculty, spec_path.resolve().parent)
    if body and body[0].strip():
        # first chapter opens the arabic numbering
        builder.stats["chapters"] = 0
    builder.render(body)
    references(doc, meta, spec_path.resolve().parent)

    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    return {"out": str(out), "stats": builder.stats, "warnings": builder.warnings,
            "faculty": faculty_key, "font": font}


def centred_block_body(doc, text: str):
    for chunk in [c for c in text.split("\n") if c.strip()]:
        para(doc, chunk.strip(), align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_first=0.5)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build a UTP document (DOCX)")
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", required=True)
    args = ap.parse_args()
    result = build(Path(args.spec), Path(args.out))
    print(f"written: {result['out']}  ({result['faculty']}, {result['font']})")
    print(f"  chapters={result['stats']['chapters']} figures={result['stats']['figures']} "
          f"tables={result['stats']['tables']} words={result['stats']['words']}")
    for w in result["warnings"]:
        print(f"WARNING: {w}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
