---
name: human_prose_rewrite
description: Use when prose reads like AI. Restore the author's voice.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [writing, editing, academic, voice, spanish, detectors]
    category: writing
    requires_toolsets: [file]
---

# Human prose rewrite

Editing pass that removes what makes a text read as machine-written and puts the author's own
rhythm back. Built for academic prose the author actually wrote (reports, essays, TFG chapters)
that is being flagged, or reads, as generated.

## When to Use

- A text "suena a IA" and must sound like its author.
- A draft is uniform: every sentence the same length, no stance, no rough edges.
- An academic submission needs its voice tightened without touching claims, data or citations.
- Do **not** use it on reference lists, code, commit messages, changelogs or API docs: those stay
  neutral and are not style-bearing.

## Orthography is not style

The corpus behind `voice-profile.md` is chat: fast typing on an English keyboard, so it drops
accents and misspells words. None of that is voice.

- A submitted document carries **correct accents, correct spelling and correct punctuation** —
  `¿…?`, `¡…!`, commas placed by the rules. The pass fixes them, never reproduces them.
- Reproducing a typo, a missing accent or a missing opening mark to "sound human" is a defect.
  A detector does not reward it and an examiner penalizes it.
- The only things taken from the corpus are rhythm, connectives, sentence span, tag questions and
  stance. Everything in the artifact column of the profile is corrected on sight.

## The five levers

| Lever | Reference | What it fixes |
|---|---|---|
| Cliché density | `references/cliche-list.md` | stock phrases, empty connectors, marketing verbs |
| Rhythm | `references/rhythm.md` | uniform sentence length, no burstiness |
| Voice and syntax | `references/active-voice.md` | passive, impersonal, nominalized sentences |
| Register | `references/register.md` | textbook tone, zero contact with the reader |
| Stance | `references/nuance.md` | flat neutrality that reads as generated |
| **Author's profile** | `references/voice-profile.md` | all of the above, calibrated to this user |
| **Academic contract** | `references/academic-contract.md` | the red lines: what may not change |

## Procedure

1. **Read the whole text first.** Count sentences per paragraph and words per sentence. A flat
   distribution (every sentence 18–25 words) is the strongest single fingerprint.
2. **Pass 1 — delete.** Strip clichés, empty openers and filler connectors, and fix spelling and
   punctuation. Deleting first means later passes work on content, not ornament.
3. **Pass 2 — structure.** Rebuild the sentence-length distribution: short declaratives next to
   longer explanatory chains. Target the author's measured baseline (`voice-profile.md`).
4. **Pass 3 — syntax.** Passive and impersonal constructions become active where the agent is
   known; nominalizations become verbs.
5. **Pass 4 — register.** Add the author's own connectives and tags, not generic ones.
6. **Pass 5 — stance.** One opinion or reservation where the author would actually have one. Not
   one per paragraph.
7. **Read it aloud.** Any sentence you cannot say in one breath, or that nobody would say, gets cut
   or split.

## Hard limits

- **Never invent facts, sources, data, quotes or citations.** A rewrite that adds a reference is
  fabrication with better style.
- **Never change a claim, a number, a conclusion or a term of art.** Voice only.
- **Never leave a spelling, accent or punctuation error in place** because the author's chat
  messages had one. That is the difference between a voice and a sloppy draft.
- **A detector percentage is not a target you can promise.** Detectors are statistical and
  unreliable in both directions: they flag human text (non-native, formulaic or technical prose)
  and pass edited machine text. This skill removes the *causes* — flat rhythm, cliché density, zero
  stance — which is also simply better writing. Report it that way, never as "this gets you under
  X%".
- **The text has to stay the author's.** The skill edits voice, not authorship; it does not produce
  the argument, the evidence or the structure of the work being handed in.

## Verification

- Diff the sentence-length distribution before and after: with a flat 18–25 word mean, the edit is
  not finished.
- `grep -ciE 'vertiginoso|es fundamental|cabe destacar|en resumen|potenciar|crucial'` on the output
  must return 0.
- Spelling and accent check (`hunspell -l -d es_ES` or equivalent) on the output: zero diff against
  the corrected draft.
- No sentence may exceed the author's measured maximum unless it is a deliberate list or a quote.
- Ask of every added sentence: could the author defend it in a viva? If not, it goes.
