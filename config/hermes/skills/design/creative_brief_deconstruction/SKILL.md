---
name: creative_brief_deconstruction
description: Use when a vague visual request must become a brief.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Brief, Art-Direction, Requirements, Design]
    category: design
    requires_toolsets: [file]
---

# Creative brief deconstruction

Turns "hazme algo bonito para el lanzamiento" into an objective brief a designer or a model
can execute: audience, one primary message, tone with do/don't, format, constraints, and the
check that decides whether the result worked. It does not pick colours or compose layouts —
that is `art_direction_and_concepting` and `visual_hierarchy_and_layout`.

## When to Use

- "hazme un banner/cartel/post", "algo para la campaña", "que se vea moderno"
- The request names a deliverable but no audience, no message, no format specs.
- Before touching a canvas, a prompt, or a token file.
- A previous version was rejected with "no es lo que buscaba" and nobody can say why.

## Prerequisites

- The deliverable's real destination (channel, platform, printed size). Format rules come
  from the destination, not from taste.
- If a brand book exists, audit it first (`brand_and_asset_auditing`) — the brief cannot
  contradict the brand.

## How to Run

```text
/creative-brief-deconstruction brief the launch banner for the new pricing page
```

## Quick Reference

| Slot | Rule |
|---|---|
| Audience | Who sees it in 2 seconds, in what context (feed, street, email) |
| Primary message | One sentence; a second message competes and loses |
| Support | Max 2 facts, or a CTA — not both |
| Tone | 3 adjectives, each with a do and a don't |
| Format | Ratio, pixels, DPI, bleed, safe area, file type |
| Constraints | Logo minimum size, legal line, mandatory text, palette |
| Success check | One sentence a stranger could apply to the output |

## Procedure

1. **Name the destination first.** Feed 1080×1350, story 1080×1920, OOH 4×3 m at 150 DPI,
   email 600 px wide. The destination fixes the ratio, the reading distance and the text
   budget.
2. **Write the audience as a situation**, not a demographic: "someone scrolling on a phone
   in the metro, 2 seconds, no sound". Demographics do not decide anything; context does.
3. **Force one primary message.** If the request has two, ask which one loses. Write it as
   the sentence the viewer should be able to repeat afterwards.
4. **Convert the adjectives into behaviour.** "Modern" → do: generous whitespace, one type
   family, no gradients; don't: drop shadows, clipart, three accents. Three adjectives is
   the cap; a fourth means the brief is not decided.
5. **Fill the format block with numbers**: canvas, ratio, DPI, bleed (3 mm print), safe area,
   max text length, file format and weight budget.
6. **List the hard constraints** the brand owns: palette, logo clear space, legal line,
   required copy in its exact wording.
7. **Write the success check**: "a person who sees it for 2 seconds can say it is about
   pricing, not about the product". If you cannot write one, the brief is still vague.
8. **Confirm the brief in one message** (max 10 lines) before producing anything. Design
   rework is almost always brief rework.

## Pitfalls

- **Interpreting "modern/minimal/premium" as a style.** They are outcomes; the brief needs
  the behaviour that produces them.
- **Two primary messages.** Guarantees a design that reads as neither.
- **Brief without a destination.** Leads to a 1:1 masterpiece that has to be cropped into a
   story later, destroying the composition.
- **Copy written after the layout.** Text length is a layout constraint; get the real words
  (or a hard character count) before designing.
- **Success check that only the author can apply** ("looks premium"). Useless for QA.
- **Skipping the confirm step** on anything that will be printed or paid for.

## Verification

Every slot in the Quick Reference table has a value, the success check is one sentence a
stranger could apply, and the format block has numbers. Re-read the brief: if a designer
could execute two different designs from it, it is not finished.
