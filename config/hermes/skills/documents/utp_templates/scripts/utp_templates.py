#!/usr/bin/env python3
"""UTP templates helper: neutral guide, official deck downloads, and a pre-flight check.

    python3 utp_templates.py list
    python3 utp_templates.py get modelo3 --color vino
    python3 utp_templates.py guide OUT.docx --titulo "..."
    python3 utp_templates.py verify FILE.docx

Stdlib only; the `.docx` check parses the package, no python-docx required.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

BASE = "https://utp.ac.pa/plantillas_utp/plantilla"
CACHE = Path.home() / ".local/share/utp-templates"
ASSET = Path(__file__).resolve().parent.parent / "assets/utp_guia_actividad.docx"
DECK = Path(__file__).resolve().parent.parent / "assets/utp_deck_modelo5_lila.pptx"

# Verified 2026-12: every file answers 200 with the pptx content type.
MODELS = {
    "institucional2015": ("plantilla-institucional-2015.pptx", "4:3", "the 2015 institutional deck, 16 layouts"),
    "modelo1": ("plantilla-utp-modelo1.pptx", "16:9", "cover plus a single content layout"),
    "modelo2": ("plantilla-utp-modelo2.pptx", "16:9", "image-led cover, section breakers"),
    "modelo3": ("plantilla-utp-modelo3.pptx", "16:9", "sidebar band, dense text layouts"),
    "modelo4": ("plantilla-utp-modelo4.pptx", "16:9", "minimal, wide margins"),
    "modelo5": ("plantilla-utp-modelo5.pptx", "16:9", "light cover, few elements"),
    "modelo6": ("plantilla-utp-modelo6.pptx", "16:9", "two-column content layouts"),
}
COLORS = ("lila", "vino")

PLACEHOLDERS = {
    "titulo": "[Título de la actividad]",
    "asignatura": "[Asignatura]",
    "facilitador": "[Nombre del facilitador]",
    "grupo": "[Grupo]",
    "fecha_asignada": "[fecha asignada]",
    "fecha_entrega": "[fecha de entrega]",
}


def url_for(model: str, color: str) -> str:
    stem, _ratio, _note = MODELS[model]
    if model == "institucional2015":
        return f"{BASE}/{stem}"
    return f"{BASE}/{stem[:-5]}-{color}.pptx"


def cmd_list(_args) -> int:
    for key, (stem, ratio, note) in MODELS.items():
        colors = "-" if key == "institucional2015" else "/".join(COLORS)
        print(f"{key:16s} {ratio:5s} {colors:10s} {note}")
        for color in (COLORS if key != "institucional2015" else ("",)):
            local = CACHE / f"{stem.rsplit('.pptx', 1)[0]}-{color}.pptx" if color else CACHE / stem
            print(f"    {'cached' if local.exists() else 'remote'}  {url_for(key, color)}")
    return 0


def cmd_get(args) -> int:
    stem, _ratio, _note = MODELS[args.model]
    name = stem if args.model == "institucional2015" else f"{stem[:-5]}-{args.color}.pptx"
    CACHE.mkdir(parents=True, exist_ok=True)
    target = Path(args.out) if args.out else CACHE / name
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and not args.force:
        print(f"already here: {target}")
        return 0
    url = url_for(args.model, args.color)
    print(f"downloading {url}")
    # The site answers 403 to the default urllib user agent; a browser UA is enough.
    request = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
        "Referer": "https://utp.ac.pa/plantillas-para-presentaciones-de-la-utp",
    })
    with urllib.request.urlopen(request, timeout=120) as response, open(target, "wb") as fh:
        shutil.copyfileobj(response, fh)
    with zipfile.ZipFile(target) as z:
        if "ppt/presentation.xml" not in z.namelist():
            target.unlink()
            print("not a pptx: the download was an HTML error page", file=sys.stderr)
            return 1
    print(f"saved: {target}")
    return 0


DECK_PLACEHOLDERS = {
    "titulo": "[Título de la presentación]",
    "nombre": "[Nombre del estudiante]",
    "cargo": "[cargo o grupo]",
    "asignatura": "[Asignatura]",
    "facilitador": "[Facilitador(a)]",
}


def cmd_deck(args) -> int:
    """Copy the clean modelo5 deck and fill the cover placeholders."""
    if not DECK.exists():
        print(f"deck asset missing: {DECK}", file=sys.stderr)
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(DECK, out)
    values = {DECK_PLACEHOLDERS[k]: v for k, v in vars(args).items()
              if k in DECK_PLACEHOLDERS and v}
    if values:
        tmp = out.with_suffix(".tmp.pptx")
        with zipfile.ZipFile(out) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
            for item in src.infolist():
                data = src.read(item.filename)
                if re.fullmatch(r"ppt/slides/slide\d+\.xml", item.filename):
                    xml = data.decode("utf-8")
                    for old, new in values.items():
                        xml = xml.replace(old, new)
                    data = xml.encode("utf-8")
                dst.writestr(item, data)
        tmp.replace(out)
    print(f"deck: {out}")
    return 0


def cmd_guide(args) -> int:
    if not ASSET.exists():
        print(f"template asset missing: {ASSET}", file=sys.stderr)
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ASSET, out)
    values = {PLACEHOLDERS[k]: v for k, v in vars(args).items()
              if k in PLACEHOLDERS and v}
    if values:
        tmp = out.with_suffix(".tmp.docx")
        with zipfile.ZipFile(out) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
            for item in src.infolist():
                data = src.read(item.filename)
                if item.filename == "word/document.xml":
                    xml = data.decode("utf-8")
                    for old, new in values.items():
                        xml = xml.replace(old, new)
                    data = xml.encode("utf-8")
                dst.writestr(item, data)
        tmp.replace(out)
    print(f"guide: {out}")
    return 0


# Identity that must never survive a copy of the source guide.
FORBIDDEN = {
    r"Docente:": "leftover facilitator watermark",
    r"Tejedor": "the original facilitator's name",
}

# The identification block has to be filled before the document is sent. Content
# placeholders ([Subtema], [Consigna...]) are the author's business: warn, do not fail.
REQUIRED_FILLED = ("[Nombre del facilitador]", "[Asignatura]", "[Grupo]",
                   "[fecha asignada]", "[fecha de entrega]")
CONTENT_MARKERS = ("[Subtema]", "[Tema general del módulo]", "[Tema principal del módulo]",
                   "[Consigna", "[Título de la actividad]")


def cmd_verify(args) -> int:
    path = Path(args.file)
    problems: list[str] = []
    with zipfile.ZipFile(path) as z:
        doc = z.read("word/document.xml").decode("utf-8")
        headers = "".join(z.read(n).decode("utf-8") for n in z.namelist()
                          if re.fullmatch(r"word/header\d*\.xml", n))
    text = re.sub(r"<[^>]+>", "", doc)
    for pattern, label in FORBIDDEN.items():
        if re.search(pattern, text) or re.search(pattern, re.sub(r"<[^>]+>", "", headers)):
            problems.append(f"{label}: /{pattern}/")
    missing = [p for p in REQUIRED_FILLED if p in text]
    if missing:
        problems.append("identification not filled: " + ", ".join(missing))
    left = sorted(set(re.findall(r"\[[^\]]{2,60}\]", text)))
    pending = [p for p in left if p not in REQUIRED_FILLED]
    if pending:
        print("WARN content placeholders still open: " + ", ".join(pending[:10]))
    rubric = next((t for t in re.findall(r"<w:tbl>.*?</w:tbl>", doc, re.S)
                   if "CRITERIOS A EVALUAR" in t), "")
    values = [int(n) for n in re.findall(r"<w:t[^>]*>(\d{1,3})</w:t>", rubric)]
    if not values:
        print("WARN rubric has no criteria or points yet")
    elif sum(values) != 100:
        problems.append(f"rubric assigns {sum(values)} points, not 100")
    for line in problems:
        print(f"FAIL {line}")
    if not problems:
        print(f"OK {path}")
    return 1 if problems else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_list = sub.add_parser("list", help="models, aspect ratio and download URLs")
    p_list.set_defaults(func=cmd_list)
    p_get = sub.add_parser("get", help="download an official deck")
    p_get.add_argument("model", choices=sorted(MODELS))
    p_get.add_argument("--color", choices=COLORS, default="lila")
    p_get.add_argument("--out")
    p_get.add_argument("--force", action="store_true")
    p_get.set_defaults(func=cmd_get)
    p_deck = sub.add_parser("deck", help="copy the clean modelo5 deck and fill the cover")
    p_deck.add_argument("out")
    for key in DECK_PLACEHOLDERS:
        p_deck.add_argument(f"--{key}", dest=key)
    p_deck.set_defaults(func=cmd_deck)
    p_guide = sub.add_parser("guide", help="copy the neutral guide and fill placeholders")
    p_guide.add_argument("out")
    for key in PLACEHOLDERS:
        p_guide.add_argument(f"--{key.replace('_', '-')}", dest=key)
    p_guide.set_defaults(func=cmd_guide)
    p_verify = sub.add_parser("verify", help="pre-flight check on a guide")
    p_verify.add_argument("file")
    p_verify.set_defaults(func=cmd_verify)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
