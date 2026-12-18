---
name: natural_human_prose_craft
description: Use when drafting prose that sounds human and concrete.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: writing
    tags: [Writing, Prose, Style, Editing]
    related_skills: [ai_pattern_editing_pass, strict_output_conciseness]
---

# Natural human prose craft

Drafts prose with varied rhythm, direct verbs and concrete detail, avoiding the formulaic habits that make text read machine-made. It does not edit finished drafts line by line; `ai_pattern_editing_pass` owns that pass.

## When to Use

- "write an essay/report/guide", "redacta esto", "make it sound human"
- A draft feels flat, padded or interchangeable with any other text on the topic.
- Deliverables where voice matters: academic work, articles, documentation, talks.

Don't use for: systematic revision of an existing draft (`ai_pattern_editing_pass`); trimming chat replies (`strict_output_conciseness`).

## Prerequisites

None. Python 3 stdlib for `scripts/prose_metrics.py` (sentence stats and filler flags).

## How to Run

Write the draft, then check its shape:

```
python3 scripts/prose_metrics.py draft.md
```

Craft rules and worked examples live in `references/rhythm-and-voice.md`.

## Procedure

1. Gather 3-5 concrete facts before writing: names, dates, numbers, sources, the specific situation. No facts means research or ask; never invent examples.
2. Open with the claim or the fact, not with framing about the topic. The first sentence should survive being read alone.
3. Vary sentence length on purpose: short sentences (5-10 words) next to long ones (20-35). Follow a long build-up with a short landing; never write ten medium sentences in a row.
4. Prefer verbs to nouns: "the team measured latency" not "latency measurements were conducted". Active voice unless the actor is unknown or irrelevant.
5. Replace abstractions with evidence: not "many users" but "38 of 120 users"; not "significant growth" but "revenue rose 14% in two quarters". Only real data.
6. End on the last concrete point or consequence. No "In summary", "In conclusion", "Overall", "En resumen" unless the genre demands a formal abstract.
7. Use contrast frames only for genuine surprises: no "It's not just X, it's Y" or "Not only... but also" as decoration.
8. Use lists for real enumerations (steps, parameters, options). Arguments and explanations stay in prose.
9. Keep one term per concept and one register throughout; first person is fine where the genre allows it.
10. Read aloud once; cut any sentence that repeats the one before it. Details in `references/rhythm-and-voice.md`.

## Pitfalls

- Swapping "delve" for "explore" fixes vocabulary, not flat structure; the sentence pattern is the tell.
- Random one-word sentences to fake burstiness read like a gimmick; rhythm follows content.
- Em dashes are fine in moderation; several per page reads formulaic, so prefer commas, colons or parentheses.
- The rule of three is a pattern, not a law; real lists have two, four or seven items.
- Concrete does not mean invented: every number, quote and case must be traceable to a source or to the user.
- AI detectors are unreliable and biased against non-native writers (Liang et al., 2023); never promise a score.
- Academic integrity rules come first: follow the institution's AI policy; this skill improves writing, it is not an evasion tool.

## Verification

`scripts/prose_metrics.py draft.md` shows sentence-length variation (stdev above ~5 words) and no filler flags; the first line carries a claim or fact; every example traces to a source or to the user.
