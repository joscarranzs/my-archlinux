---
name: cross_source_fact_triangulation
description: Use when a claim must be cross-checked across sources.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: research
    tags: [Research, Verification, Contradictions]
    related_skills: [primary_source_verification]
---

# Cross-Source Fact Triangulation

Confirms, qualifies or flags a claim by testing it against sources of different origin, and separates confirmed fact from opinion, marketing and single-source assertions. Assumes you know how to pin a primary source (`primary_source_verification`).

## When to Use

- The answer states facts that could be wrong, disputed or stale, or the user asks "is this true?".
- Two sources disagree, or one source makes a strong claim in a promotional tone.
- Research, comparisons, due diligence, buying decisions, health or legal-adjacent questions.

Don't use for: single-artifact lookups answered by one document; creative or opinion requests.

## Prerequisites

None. Research tools: `web_search`, `web_extract`, `browser_exec`, plus `execute_code` for comparing figures or tables.

## How to Run

Split the claim into atomic facts, corroborate each with two or more independent origins, and label the result in `templates/claims-table.md`. Answer in the user's language; keep statuses explicit.

## Procedure

1. **Split into atomic claims.** Each checkable alone: a number, date, identity, capability, price, mechanism. Keep the user's framing so you do not answer a different question.
2. **Find independent corroboration.** Independence means different origin: not a mirror, repost, translation or second article quoting the same press release, paper or dataset. Trace each source upstream (see `references/evidence-tiers.md`).
3. **Label each claim.** One of: confirmed, single-source, disputed, opinion, outdated in `templates/claims-table.md`.
4. **Test for contradictions deliberately.** Search the negative framing and failure modes (not supported, deprecated, bug, recall, correction, erratum) plus issue trackers and changelogs. Most conflicts are date or version differences: align versions and dates before calling it a contradiction.
5. **Weigh what remains.** Primary beats secondary; specific beats vague; current beats old for time-sensitive facts; independent measurement beats vendor benchmark or press release.
6. **Resolve or expose.** If sources still disagree after alignment, report both sides with sources and say what evidence would settle it. Never average, never silently pick the convenient one.
7. **Separate fact from persuasion.** Mark vendor claims, marketing copy, advocacy and speculation as such, even when repeated widely.

## Pitfalls

- Circular reporting: five articles citing the same anonymous source are one origin, not five.
- Absence of evidence is not evidence of absence; write "not found", not "false".
- A vendor's benchmark, press release and FAQ are the same origin.
- Old and new docs disagreeing usually means a version change; check dates before alleging a conflict.
- Fluency is not corroboration: repeated text can still trace to one unreferenced summary.

## Verification

Each material claim carries a status and at least one opened source; every contradiction is either explained by a version or date difference, or reported unresolved with both positions.
