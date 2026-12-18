---
name: ai_pattern_editing_pass
description: Use when editing a draft to remove stiff AI patterns.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: writing
    tags: [Writing, Editing, Prose, Revision]
    related_skills: [natural_human_prose_craft, strict_output_conciseness]
---

# AI pattern editing pass

Revises an existing draft to remove inflated adjectives, artificial symmetry, unnecessary lists and stiff phrasing, while preserving facts and citations. `natural_human_prose_craft` owns first-draft craft; this skill is the revision pass.

## When to Use

- "edit this draft", "make it sound less like AI", "revisa este texto", "tighten this"
- A document reads padded, symmetrical or formulaic.
- Before submitting academic or professional prose.

Don't use for: writing from scratch (`natural_human_prose_craft`); trimming chat replies (`strict_output_conciseness`).

## Prerequisites

The draft as text or file. Optional: Python 3 stdlib for the metrics script owned by `natural_human_prose_craft`.

## How to Run

Work through `templates/edit-checklist.md` with `references/pattern-catalogue.md` open, then compare before/after metrics with the prose_metrics script from `natural_human_prose_craft`.

## Procedure

1. Read the whole draft once without editing; write its thesis in one sentence and mark the three weakest paragraphs. Done when you can name what the piece argues.
2. Cut inflated adjectives and hype nouns (crucial, pivotal, robust, seamless, comprehensive, vibrant, intricate, meticulous, profound, unwavering, rich tapestry). Keep an adjective only when it states a verifiable property.
3. Remove artificial symmetry: "not only X but also Y", "It's not just X, it's Y", tricolons built for rhythm, mirrored paragraph openings, "on one hand / on the other hand" without a real trade-off.
4. Delete empty openers and closers: "In conclusion", "In summary", "Overall", "In today's...", "It is worth noting". End on the last point.
5. Convert bullet lists that argue into prose; keep lists for real enumerations and break the identical bold-lead-in rhythm of the ones that stay.
6. Rewrite stiff passages sentence by sentence: subject first, verb early, cut nominalisations ("perform an analysis" to "analyze"), split sentences over 30 words, mix lengths, prefer the short word.
7. Trim hedges and repetition: repeated sentence starters, "it is important to note", "may potentially", "can be seen as"; keep a hedge only where uncertainty is real.
8. Preserve every fact, number, citation and term; never add claims to fill a gap, flag the gap instead.
9. Compare before/after metrics and read the result aloud. Done when filler flags are gone and no fact changed.
10. Say plainly that no edit guarantees a detector percentage; detectors are probabilistic and biased (Liang et al., 2023; OpenAI retired its classifier in July 2023; Turnitin says its score is not a sole basis for action).

## Pitfalls

- Synonym swaps ("delve" to "explore") leave the flat structure intact.
- Over-cutting removes the author's voice; the target is clear and specific, not minimal.
- Replacing "not only... but also" with another binary frame keeps the symmetry.
- Checkers flag human writing too; false positives are documented and higher on non-native English and formulaic text.
- Detector scores shift with model updates and between tools; they do not measure authorship.
- Never rewrite citations, numbers or technical terms to make text flow.
- Don't add anecdotes or invented examples to sound human.
- Academic integrity policy overrides style: disclose AI assistance where the institution requires it.

## Verification

Metrics show filler and vocabulary flags gone, sentence-length variation kept or improved, and a diff check confirms no fact, citation or number changed; `templates/edit-checklist.md` is complete.
