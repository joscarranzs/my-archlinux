#!/usr/bin/env python3
"""Turn a UTP course guide into a neutral, reusable template.

The guide keeps the university's own header, section order, tables and rubric.
Everything author-specific (facilitator, subject, group, dates, the signature
watermark, the actual problem statements) is replaced.

Run with: uv run --with python-docx python make_template.py IN.docx OUT.docx
"""
from __future__ import annotations

import re
import sys
import zipfile
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

LOREM = ("Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor "
         "incididunt ut labore et dolore magna aliqua.")
LOREM_2 = ("Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip "
           "ex ea commodo consequat.")
LOREM_3 = ("Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu "
           "fugiat nulla pariatur.")

INFO_BLOCK = {
    0: "Facilitador(a): [Nombre del facilitador]\tAsignatura: [Asignatura]",
    1: ("Estudiante: _________________________________ Fecha asignada: [fecha asignada]"
        "\t\tGrupo: [Grupo]"),
    2: "Estudiante: _________________________________ Fecha de entrega: [fecha de entrega]",
}

# Section headings and rubric labels that carry the old activity's name.
FIXUPS = {
    "EVALUACIÓN TAREA #1": "EVALUACIÓN DE LA ACTIVIDAD",
}

# Blocks whose body is specific to one subject or one course's rules. Each one is
# replaced wholesale by descriptive placeholders, keeping the formatting of its
# first paragraph (list style included).
BLOCKS = [
    ("METODOLOGÍA SUGERIDA", "ENUNCIADO", [
        "[Describa la metodología: trabajo individual o en grupo, práctica, exposición, "
        "resolución de problemas, tutoría.]",
    ]),
    ("RECURSOS", "RESULTADOS", [
        "[Enumere los recursos necesarios: bibliografía, plataforma, equipo y material "
        "de trabajo.]",
    ]),
    ("PROCEDIMIENTO", "RECURSOS", [
        "[Indique cómo se organiza el trabajo: individual o en grupos de N integrantes.]",
        "[Indique los requisitos previos: lecturas, teoría o material a revisar antes.]",
        "[Indique cómo debe renombrarse el archivo y en qué formato se entrega.]",
        "[Indique la fecha y el medio de entrega, y la penalización por entrega tardía.]",
    ]),
]

# The template must not assume the shape of the activity: a workshop with numbered
# problems reads wrong on a lab report. One generic development section carries any of them.
DEVELOPMENT_HEADING = "DESARROLLO"
DEVELOPMENT_LINES = [
    "[Desarrolle aquí la actividad, dejando el procedimiento a la vista.]",
    "",
    "",
]


def text_of(el) -> str:
    return "".join(t.text or "" for t in el.iter(qn("w:t")))


def set_text(el, text: str) -> None:
    """Replace a paragraph's text, keeping the first run's formatting."""
    runs = el.findall(qn("w:r"))
    if not runs:
        run = OxmlElement("w:r")
        el.append(run)
        runs = [run]
    first = runs[0]
    for t in first.findall(qn("w:t")):
        first.remove(t)
    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    first.append(t)
    for r in runs[1:]:
        el.remove(r)


def build_paragraph(ppr, rpr, text: str):
    p = OxmlElement("w:p")
    if ppr is not None:
        p.append(deepcopy(ppr))
    r = OxmlElement("w:r")
    if rpr is not None:
        r.append(deepcopy(rpr))
    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    r.append(t)
    p.append(r)
    return p


def strip_watermarks(docx_path: Path) -> None:
    """Delete the VML text watermark (the facilitator's signature) from every header."""
    tmp = docx_path.with_suffix(".tmp.docx")
    with zipfile.ZipFile(docx_path) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if re.fullmatch(r"word/header\d*\.xml", item.filename):
                xml = data.decode("utf-8")
                for marker in ("PowerPlusWaterMarkObject", "Docente:"):
                    xml = re.sub(rf"<w:pict[^>]*>(?:(?!</w:pict>).)*?{marker}.*?</w:pict>",
                                 "", xml, flags=re.S)
                # "GUÍA DE ACTIVIDAD N° 1" -> "N° #": the guide number is a blank to fill.
                xml = re.sub(r"(>N°</w:t>.*?<w:t[^>]*>)\s*\d+(</w:t>)", r"\1 #\2", xml, flags=re.S)
                # "TAREA" -> the list of deliverable types it can be.
                xml = re.sub(
                    r"<w:t>T</w:t>(.*?)<w:t[^>]*>AREA\s*</w:t>",
                    r'<w:t xml:space="preserve">[TAREA, TALLER, LABORATORIO, PROYECTO]</w:t>'
                    r"\1<w:t></w:t>",
                    xml, flags=re.S)
                data = xml.encode("utf-8")
            if item.filename == "docProps/core.xml":
                data = re.sub(rb"<dc:creator>[^<]*</dc:creator>", b"<dc:creator></dc:creator>", data)
                data = re.sub(rb"<cp:lastModifiedBy>[^<]*</cp:lastModifiedBy>",
                              b"<cp:lastModifiedBy></cp:lastModifiedBy>", data)
                data = re.sub(rb"<dc:title>[^<]*</dc:title>",
                              b"<dc:title>Gu\xc3\xada de Actividad</dc:title>", data)
            dst.writestr(item, data)
    tmp.replace(docx_path)


def main(src: Path, out: Path) -> int:
    doc = Document(str(src))
    body = doc.element.body

    # 1) Information block: rebuild the three lines so no split-run value survives.
    paragraphs = list(body.iterchildren(qn("w:p")))
    for index, text in INFO_BLOCK.items():
        set_text(paragraphs[index], text)

    # 2) Replace the problem block wholesale: keep the formatting of the original
    #    heading and body paragraphs, drop every figure, table and answer box inside it.
    items = list(body.iterchildren())

    def idx(prefix: str) -> int:
        for i, el in enumerate(items):
            if el.tag == qn("w:p") and text_of(el).strip().startswith(prefix):
                return i
        raise SystemExit(f"marker not found: {prefix!r}")

    first_problem = idx("Problema 1")
    procedure = idx("PROCEDIMIENTO")

    heading = items[first_problem]
    heading_ppr = heading.find(qn("w:pPr"))
    heading_rpr = None
    for run in heading.findall(qn("w:r")):
        if run.find(qn("w:t")) is not None:
            heading_rpr = run.find(qn("w:rPr"))
            break
    body_source = items[first_problem + 1] if items[first_problem + 1].tag == qn("w:p") else heading
    body_ppr = body_source.find(qn("w:pPr"))
    body_rpr = None
    for run in body_source.findall(qn("w:r")):
        if run.find(qn("w:t")) is not None:
            body_rpr = run.find(qn("w:rPr"))
            break

    anchor = items[procedure]
    for el in items[first_problem:procedure]:
        el.getparent().remove(el)

    anchor.addprevious(build_paragraph(heading_ppr, heading_rpr, DEVELOPMENT_HEADING))
    for line in DEVELOPMENT_LINES:
        anchor.addprevious(build_paragraph(body_ppr, body_rpr, line))

    # 3) Section text: headings, fixups and placeholder prose.
    for el in list(body.iterchildren(qn("w:p"))):
        text = text_of(el).strip()
        if not text:
            continue
        if text in FIXUPS:
            set_text(el, FIXUPS[text])
            continue
        if text.startswith("TÍTULO DE LA EXPERIENCIA"):
            set_text(el, "TÍTULO DE LA EXPERIENCIA: [Título de la actividad]")
        elif text.startswith("Módulo I:"):
            set_text(el, "Módulo [N]: [Tema general del módulo]")
        elif text.startswith("ESTRUCTURA DE DATOS TIPO"):
            set_text(el, "1. [Tema principal del módulo]")
        elif text.startswith("ENUNCIADO"):
            set_text(el, "ENUNCIADO: [Describa qué se pide, con qué datos o material cuenta "
                         "el estudiante y en qué formato se entrega el resultado.]")
        elif re.fullmatch(r"[12]\.\s.*", text):
            set_text(el, "[Subtema]")  # numbered right after this loop
        elif text.startswith(("Establecer diferencias", "Representar árboles")):
            set_text(el, "[Objetivo general: qué debe lograr el estudiante al terminar "
                         "la actividad, en una línea.]"
                    if "Establecer" in text else
                    "[Objetivo específico: resultado observable que se evaluará.]")
        elif text.startswith("Estudiante:") and "Fecha:" in text:
            set_text(el, "Estudiante: _________________________________\t\t\tFecha:  __/__/____")

    # 3b) TEMAS: module line, then 1. / 1.1 / 1.2, with the subitems indented.
    paras = list(body.iterchildren(qn("w:p")))
    module_at = next((i for i, p in enumerate(paras)
                      if text_of(p).strip().startswith("Módulo [N]")), None)
    if module_at is not None:
        # The originals carry an automatic list number; a literal "1." on top of it
        # renders as "1.  1.", so the numbering is removed and typed by hand.
        temas = [("1. [Tema principal del módulo]", 0),
                 ("1.1 [Subtema]", 720),
                 ("1.2 [Subtema]", 720)]
        for offset, (label, indent) in enumerate(temas, start=1):
            target = paras[module_at + offset]
            set_text(target, label)
            ppr = target.find(qn("w:pPr"))
            if ppr is None:
                ppr = OxmlElement("w:pPr")
                target.insert(0, ppr)
            for num in ppr.findall(qn("w:numPr")):
                ppr.remove(num)
            for old in ppr.findall(qn("w:ind")):
                ppr.remove(old)
            ind = OxmlElement("w:ind")
            ind.set(qn("w:left"), str(indent))
            ind.set(qn("w:hanging"), "0")
            ppr.append(ind)

    # 4) Tables: empty the bibliography rows, generic criteria in the rubric.
    for table in doc.tables:
        head = [c.text.strip().upper() for c in table.rows[0].cells]
        if head[:1] == ["AUTOR"]:
            # The rows carry an automatic list number ("5.") that survives an empty
            # text: drop the numbering with the text, and keep three blank rows.
            for row in list(table.rows)[1:]:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        set_text(p._element, "")
                        ppr = p._element.find(qn("w:pPr"))
                        if ppr is not None:
                            for num in ppr.findall(qn("w:numPr")):
                                ppr.remove(num)
            for row in list(table.rows)[4:]:
                table._tbl.remove(row._tr)
        elif head[:1] == ["CRITERIOS A EVALUAR"]:
            # Criteria and weights differ per subject: ship empty rows to fill in.
            criteria = [("[Criterio de evaluación]", "")] * 5
            for i, row in enumerate(list(table.rows)[1:]):
                if i >= len(criteria):
                    table._tbl.remove(row._tr)
                    continue
                for cell, value in zip(row.cells, criteria[i]):
                    for p in cell.paragraphs:
                        set_text(p._element, value)

    # 5) The rubric repeats the activity title; make it the generic one. Only the
    #    paragraph right after the rubric heading, never the TEMAS line.
    seen_rubric_heading = False
    for el in list(body.iterchildren(qn("w:p"))):
        stripped = text_of(el).strip()
        if stripped.startswith("EVALUACIÓN DE LA ACTIVIDAD"):
            seen_rubric_heading = True
            continue
        if seen_rubric_heading and stripped:
            set_text(el, "[Título de la actividad]")
            break

    # 6) Subject-specific blocks become descriptive placeholders.
    for start_marker, end_marker, lines in BLOCKS:
        paras = list(body.iterchildren(qn("w:p")))
        begin = next((i for i, p in enumerate(paras)
                      if text_of(p).strip().startswith(start_marker)), None)
        end = next((i for i, p in enumerate(paras)
                    if text_of(p).strip().startswith(end_marker)), None)
        if begin is None or end is None or end <= begin + 1:
            continue
        template = paras[begin + 1]
        ppr = template.find(qn("w:pPr"))
        rpr = None
        for run in template.findall(qn("w:r")):
            if run.find(qn("w:t")) is not None:
                rpr = run.find(qn("w:rPr"))
                break
        anchor_el = paras[end]
        for p in paras[begin + 1:end]:
            p.getparent().remove(p)
        for line in lines:
            anchor_el.addprevious(build_paragraph(ppr, rpr, line))

    # 7) Keep the bibliography heading with its table: without keepNext the heading
    #    stays at the bottom of one page and the table starts the next one.
    for el in list(body.iterchildren(qn("w:p"))):
        if text_of(el).strip().startswith("BIBLIOGRAFIA"):
            ppr = el.find(qn("w:pPr"))
            if ppr is None:
                ppr = OxmlElement("w:pPr")
                el.insert(0, ppr)
            if ppr.find(qn("w:pageBreakBefore")) is None:
                ppr.append(OxmlElement("w:pageBreakBefore"))
            break

    # 8) The bibliography table must not split across pages: repeat its header row
    #    and forbid breaking a row in two.
    for table in doc.tables:
        head = [c.text.strip().upper() for c in table.rows[0].cells]
        if head[:1] != ["AUTOR"]:
            continue
        for row in table.rows:
            trpr = row._tr.get_or_add_trPr()
            if trpr.find(qn("w:cantSplit")) is None:
                trpr.append(OxmlElement("w:cantSplit"))
        first_trpr = table.rows[0]._tr.get_or_add_trPr()
        if first_trpr.find(qn("w:tblHeader")) is None:
            first_trpr.append(OxmlElement("w:tblHeader"))

    # 9) Notes belong to whoever teaches the course: one prompt, not her rules.
    notes = [p for p in body.iterchildren(qn("w:p"))
             if text_of(p).strip().startswith(("Traiga esta guía impresa",
                                               "Estudiante ausente el día"))]
    if notes:
        set_text(notes[0], "[Indique aquí las condiciones de entrega, presentación o "
                           "asistencia que apliquen.]")
        for extra in notes[1:]:
            extra.getparent().remove(extra)

    doc.save(str(out))
    strip_watermarks(out)
    print(f"written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2])))
