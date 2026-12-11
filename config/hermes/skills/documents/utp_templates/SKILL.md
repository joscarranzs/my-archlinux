---
name: utp_templates
description: Use when building UTP activity guides or slide decks.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [documents, docx, pptx, utp, panama, academic, templates]
    category: documents
    requires_toolsets: [file, terminal]
---

# UTP documents and decks

Deliverables for the Universidad Tecnológica de Panamá: the course guide (guía de actividad,
form FC-FISC-1-8-2020) as a `.docx`, and presentations from the university's own PowerPoint
templates. Both keep the institution's layout; only the content is authored.

## When to Use

- A course assignment must be handed in on the UTP guide form.
- A lab report, project report or defence needs the institutional cover and rubric.
- A presentation must carry the UTP/FISC branding instead of a generic theme.
- Not for prose editing: a guide's wording is your own, `human_prose_rewrite` is the other lane.

## Two lanes

| Lane | Source | Where |
|---|---|---|
| Activity guide (.docx) | `assets/utp_guia_actividad.docx`, neutralised from a real FISC guide | `references/guide-anatomy.md` |
| Presentation (.pptx) | `assets/utp_deck_modelo5_lila.pptx` (modelo5 lila, sample slides removed, FISC seal on the cover, 11 layouts) or any of the 13 official models | `references/deck-models.md` |

## Procedure — guide

1. `python3 scripts/utp_templates.py guide ~/Documents/utp/2026_Guia_Actividad.docx \
   --titulo "..." --asignatura "..." --facilitador "..." --grupo "..." \
   --fecha-asignada "1/mayo/2026" --fecha-entrega "8/mayo/2026"`
   — copies the neutral template and fills the bracketed placeholders.
2. Replace every `[placeholder]` that remains: objectives, subtopics, problem statements.
3. Keep the rubric arithmetic at 100 points. If you add or drop a problem, adjust the rubric
   rows in the same edit.
4. Export to PDF and read it once (`soffice --headless --convert-to pdf`) before sending.

## Procedure — deck

1. `python3 scripts/utp_templates.py deck ~/Documents/utp/Exp1_Grafos.pptx \
   --titulo "..." --nombre "..." --cargo "..." --asignatura "..." --facilitador "..."`
   — copies the clean modelo5 deck and fills the cover.
2. Add the content slides **from the layout gallery**: the deck ships with the master and 11
   layouts, and no sample slides to delete.
3. If the course uses another model or the wine colour:
   `python3 scripts/utp_templates.py list` then
   `python3 scripts/utp_templates.py get modelo3 --color vino`, and build from that file's
   layouts instead — remember those arrive with two sample slides carrying someone else's
   content, so remove them first.
4. Check the aspect ratio before pasting figures: a 4:3 picture on a 16:9 slide leaves bands.

## Rules

- **Never ship another person's identity.** The template in `assets/` was stripped of the
  facilitator's name, the subject, the group and the signature watermark
  (`Docente: …` VML text in every header). If a guide arrives from a professor, strip those
  again before reusing it; a leftover watermark is a real problem, not a cosmetic one.
- **Do not restyle the institutional header.** University name, faculty, department, the
  FC-FISC form code and the two seals are the part that makes the document valid.
- **Colour is a per-faculty choice, not taste:** `lila` and `vino` are the two published
  variants; pick the one the course uses and keep it across all slides.
- **File naming follows the guide itself:** `T[N]_ApellidoNombreDeUnEstudiante.docx` in the
  neutral template; keep whatever convention the professor states in section F.
- **One template per deliverable.** Mixing two models' masters produces inconsistent footers.

## Verification

```bash
python3 scripts/utp_templates.py verify ~/Documents/utp/2026_Guia_Actividad.docx
```

It **fails** on a `Docente:` watermark, on the source facilitator's name, on an unfilled
identification block and on a rubric that does not assign exactly 100 points. Open content
placeholders (`[Subtema]`, `[Consigna…]`) are printed as `WARN`, since filling them is the
job the document exists for. Run it before sending anything.

Then convert to PDF and look at every page: pagination breaks belong to headings, never inside
a problem's list of asks.
