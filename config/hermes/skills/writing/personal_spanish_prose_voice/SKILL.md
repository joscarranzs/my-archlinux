---
name: personal_spanish_prose_voice
description: Use when writing in the user's Spanish prose voice.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: writing
    tags: [Writing, Voice, Spanish, Prose]
    related_skills: [natural_human_prose_craft, ai_pattern_editing_pass]
---

# Personal Spanish prose voice

Replicates the user's own Spanish prose rhythm and stance from their sample: first-person openers, long comma-chained clauses, earnest moral clarity and repetition for emphasis. It is for the user's own texts (opinion, reflection, personal statements, Spanish chat replies), never for impersonating another person.

Hard rule: imitate rhythm, structure and stance only. Spelling, accents and punctuation are always corrected, because the typos and missing tildes in the sample come from fast typing on an English keyboard, not from style.

## When to Use

- "escribe esto con mi estilo", "en mi voz", "replicate my rhythm"
- Opinion or reflective prose in Spanish written for the user.
- Rewriting a neutral draft into the user's voice.

Don't use for: formal academic deliverables where the register must stay neutral (`natural_human_prose_craft`); English artifacts or code; generic AI-pattern cleanup (`ai_pattern_editing_pass`).

## Prerequisites

None. Python 3 stdlib for `scripts/voice_check.py`.

## How to Run

Draft in the voice, then check the shape:

```
python3 scripts/voice_check.py draft.txt
```

The sample, measured profile and rewrite examples live in `references/voice-profile.md`.

## Procedure

1. Follow the three-move arc: what I want to say about the world, what worries me personally, what I wish for. One paragraph per move, in that order.
2. Open every paragraph with a first-person verb: "Quiero expresar que...", "Me preocupa que...", "Deseo...". Repeat the same opener when you need emphasis (anaphora).
3. Build long sentences with commas, not semicolons or dashes: chain three or four clauses (fact, grievance, consequence) and close with a period. Aim for 25-45 words per sentence; one short sentence (8-12 words) can break the chain.
4. Keep the lexicon everyday and concrete: "se roban el dinero", "irse al carajo", "luchar aún más", "algo básico". No jargon, no "paradigma" or "sinergia".
5. Repeat key words instead of hunting synonyms: "mundo... mundo", "algo personal... algo personal", "no imponer... imponerlas". Repetition is emphasis, not a flaw.
6. Add a self-qualification when a claim could be misread: "no digo que hay que prohibirla, sino que se quede como algo personal". Use "sino que" only for real corrections.
7. State the values plainly: paz, amor, dignidad, oportunidad "que todos merecemos". No irony, no hedging, no closing summary.
8. Fix spelling and accents in anything delivered: missing tildes and forms like "anio" are keyboard artifacts, never style. Keep the colloquial grammar, correct orthography.
9. Read aloud and run `scripts/voice_check.py`; adjust until it passes.

## Evolving profile

The current profile rests on one 120-word sample and is provisional. Whenever the user shares new Spanish text they wrote, harvest it:

1. Append the raw sample to `references/sample-corpus.md` with date, context and register (keep typos as artifact).
2. Measure it with `scripts/voice_check.py` and compare against the metrics table in `references/voice-profile.md`.
3. Promote a trait into the profile only when two or more samples agree; demote or drop rules a new sample contradicts.
4. Update the profile metrics and revision log, re-run the validator, and push the library (see `hermes_skills_library_maintenance`).

## Pitfalls

- Never copy typos or missing accents into a deliverable; the voice is rhythm and stance, not spelling errors.
- Don't turn the voice into caricature: three paragraphs is the natural length, and forced catchphrases beyond the sample's own feel fake.
- Long comma chains still need one idea per clause; a 60-word sentence should be split.
- The register is earnest, not sarcastic; irony and rhetorical questions are out of voice.
- Never invent facts, statistics or personal experiences to sound more authentic.
- Not for faking authorship or chasing detector scores; it is for the user's own texts.
- Register flexibility: chat replies may stay casual; formal academic work keeps the same clarity with full punctuation.

## Verification

`scripts/voice_check.py draft.txt` exits 0: each paragraph opens with a first-person marker, mean sentence length sits in 20-50 words, commas per sentence are at least 1.2, and there are no bullet lists, banned connectors or semicolons.
