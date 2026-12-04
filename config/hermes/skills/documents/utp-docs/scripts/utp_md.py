#!/usr/bin/env python3
"""Tiny Markdown dialect -> deck spec, so decks are written as text.

Dialect:
    ---                      # optional front matter, key: value
    model: 2
    color: vino
    unit: Facultad de Ingeniería de Sistemas Computacionales
    author: Joscarranzs
    date: Diciembre de 2026
    ---

    # Título de la presentación        -> cover title
    ## Título de diapositiva          -> bullet slide
    - punto                            -> level 0
      - subpunto                       -> level 1
    ## [Sección] Marco de referencia   -> divider slide
    ## [Imagen] Diagrama de red        -> picture slide; next non-empty line `path :: caption`
    ## [Cifras] Resultados             -> stat blocks; lines `valor :: etiqueta`
    ## [Cierre] Gracias                -> closing slide; following lines are contacts

Anything else is ignored. Use the JSON spec when you need exact control.
"""

from __future__ import annotations

import re


def _front_matter(text: str) -> tuple[dict, list[str]]:
    meta: dict[str, str] = {}
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for i, line in enumerate(lines[1:], start=1):
            if line.strip() == "---":
                return meta, lines[i + 1:]
            if ":" in line:
                key, value = line.split(":", 1)
                meta[key.strip()] = value.strip().strip('"\'')
    return meta, lines


def deck_spec(text: str) -> dict:
    meta, lines = _front_matter(text)
    spec = {
        "model": int(meta.get("model", 1)),
        "color": meta.get("color", "lila"),
        "cover": {},
        "slides": [],
    }
    if meta.get("unit"):
        spec["cover"]["unit"] = meta["unit"]
    for key in ("author", "date"):
        if meta.get(key):
            spec["cover"][key] = meta[key]

    current = None
    for raw in lines:
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("# "):
            spec["cover"]["title"] = stripped[2:].strip()
            current = None
            continue
        if stripped.startswith("## "):
            head = stripped[3:].strip()
            m = re.match(r"^\[(sección|seccion|imagen|cifras|cierre)\]\s*(.*)$", head, re.I)
            if m:
                kind = m.group(1).lower().replace("seccion", "sección")
                title = m.group(2).strip()
                kind = {"sección": "section", "imagen": "image",
                        "cifras": "stats", "cierre": "closing"}[kind]
                current = {"kind": kind, "title": title}
                if kind == "closing":
                    current["lines"] = []
                spec["slides"].append(current)
                continue
            current = {"kind": "bullets", "title": head, "bullets": []}
            spec["slides"].append(current)
            continue
        if current is None:
            continue
        kind = current["kind"]
        if kind == "bullets":
            m = re.match(r"^(\s*)-\s+(.*)$", line)
            if m:
                level = 1 if len(m.group(1)) >= 2 else 0
                current["bullets"].append({"t": m.group(2).strip(), "level": level})
        elif kind == "image":
            if "::" in stripped:
                path, caption = stripped.split("::", 1)
                current["path"] = path.strip()
                current["caption"] = caption.strip()
            elif not current.get("path"):
                current["path"] = stripped
        elif kind == "stats":
            value, _, label = stripped.partition("::")
            current.setdefault("items", []).append({"value": value.strip(), "label": label.strip()})
        elif kind == "closing":
            if not stripped.startswith("-"):
                current["lines"].append(stripped)
        elif kind == "section":
            current.setdefault("subtitle", stripped)
    for slide in spec["slides"]:
        if slide["kind"] == "section" and slide.get("subtitle") and \
                not isinstance(slide.get("subtitle"), str):
            slide["subtitle"] = " ".join(slide["subtitle"])
    if not spec["cover"].get("title"):
        raise SystemExit("cover title missing: add a '# Titulo' line")
    return spec


if __name__ == "__main__":
    import json
    import sys

    print(json.dumps(deck_spec(open(sys.argv[1], encoding="utf-8").read()), ensure_ascii=False, indent=1))
