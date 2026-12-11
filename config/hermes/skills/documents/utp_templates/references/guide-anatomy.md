# UTP activity guide anatomy (FC-FISC-1-8-2020)

The neutral template `assets/utp_guia_actividad.docx` reproduces this document. Every section
letter is fixed by the form; only the content changes.

## Page 1 — identification and statement

| Block | Content | Notes |
|---|---|---|
| Header band | UNIVERSIDAD TECNOLÓGICA DE PANAMÁ / FACULTAD / DEPARTAMENTO, `GUÍA DE ACTIVIDAD N° #`, `[TAREA, TALLER, LABORATORIO, PROYECTO]`, form code `FC-FISC-1-8-2020` | in the Word header, not the body; leave it alone |
| Seals | UTP (left) and FISC (right) | part of the header images |
| Identification | `Facilitador(a)`, `Asignatura`, four `Estudiante` lines, `Fecha asignada`, `Fecha de entrega`, `Grupo` | tab-aligned; the asset has the dates and group on the right of the student lines |
| A | `TÍTULO DE LA EXPERIENCIA` | activity title |
| B | `TEMAS` | `Módulo [N]: tema general`, then `1. [Tema principal]` with `1.1` / `1.2` indented underneath. The numbering is typed, not automatic: the source paragraphs carried a list number and a literal `1.` rendered as `1.  1.` |
| C | `OBJETIVO(S)` | one objective per line, verb first |
| D | `METODOLOGÍA SUGERIDA` | bracketed prompt: individual or group work, practice, presentation, problem solving, tutoring. The original list belongs to one course, so the template ships a placeholder |
| E | `ENUNCIADO` | the instruction paragraph |
| — | `DESARROLLO` | unlettered block: one placeholder line and space for the answer. The template deliberately does **not** ship numbered `Problema N` blocks: those belong to a workshop, not to a lab report or an essay |

## Pages 2+ — procedure to rubric

| Block | Content |
|---|---|
| F | `PROCEDIMIENTO` — four bracketed prompts: how the work is organised, prior reading, file naming and format, date and medium of delivery with the late penalty |
| G | `RECURSOS` — platform, bibliography, internet, computer, stationery |
| H | `RESULTADOS (OPCIONAL, DE ACUERDO A LA ACTIVIDAD)` — normally holds an instruction not to write there |
| I | `BIBLIOGRAFIA` — table AUTOR / NOMBRE DEL LIBRO / EDITORIAL |
| J | `RÚBRICAS` — centred `EVALUACIÓN DE LA ACTIVIDAD`, activity title, the four student lines and the date, then the criteria table |
| Notes | one bracketed prompt for the delivery, presentation or attendance conditions — the original guide's rules belonged to one professor |

The rubric table is `CRITERIOS A EVALUAR / Ptos Asignados / Ptos Obtenidos.` and must total
100 once it is filled. The template ships five rows reading `[Criterio de evaluación]` with the
points blank: criteria and weights change per subject, so they are never guessed. Fill them and
keep the total at 100 — `verify` fails when the numbers are there and do not add up.

## File naming

Section F states it: `T[N]_ApellidoNombreDeUnEstudiante.docx`. The neutral template keeps the
convention with the number bracketed.

## Formatting facts worth preserving

- Letter page size, portrait; the guide is printed and handed in.
- The identification block uses tabs, not tables: keep the tab stops or the columns drift.
- Highlighted instructions (`No se recibirán tareas individuales`, the Teams deadline) are
  instructor emphasis; keep the highlight when the text survives.
- Bold dates and the underlined student lines are part of the form.

## What the neutralisation removed

Facilitator name, subject, group code, both dates, the `Docente: …` signature watermark in all
three headers (VML `PowerPlusWaterMarkObject`), the original problems and figures, and the
document metadata (creator `DELL`, last-modified `Maria Tejedor`).

`scripts/neutralise_source_guide.py` is the pass that did it, kept as a starting point: it
finds each block by marker text and rebuilds it, so it can be pointed at another professor's
guide. The shipped asset has been hand-refined since; regenerate and diff, do not assume the
script reproduces the asset byte for byte.
