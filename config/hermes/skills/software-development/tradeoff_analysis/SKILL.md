---
name: tradeoff_analysis
description: Use when picking between designs with real constraints.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Architecture, Tradeoffs, ADR, Decisions]
    category: software-development
    requires_toolsets: [file, terminal]
---

# Tradeoff analysis

Compares at least two options that could actually ship, scores them against constraints
with numbers, picks one, and records what would reverse the decision. It does not implement
and does not benchmark what it has not measured.

## When to Use

- "qué opción es mejor", "Postgres o SQLite", "esto escala?", "merece la pena refactorizar"
- A choice that is expensive to undo: schema, public API, vendor, on-disk format, auth model.
- Two designs both look fine and the tie is being broken by taste.
- Before writing an ADR that will be quoted back at you.

## Prerequisites

- The constraints, with numbers. If nobody has them, propose defaults and label them as
  assumptions in the output.
- `technical_documentation` for the ADR format once the decision is made.

## How to Run

```text
/tradeoff-analysis queue vs direct calls for the webhook retries, 200 rps peak
```

## Quick Reference

| Axis | Ask |
|---|---|
| Correctness risk | What breaks silently if this is wrong? |
| Latency / complexity | p50, p95, ops surface added |
| Operational cost | Who pages when it fails at 3am? |
| Reversibility | Cost to undo in a month |
| Migration | Cost to move existing data or clients |

## One-way door gate

Run this before the axes, and say which door you are at:

- **Reversible** — a deploy, a config value, a feature flag, an index, a library behind an
  interface. Decide fast, record one line, move. If you can undo it within a month without a
  data migration, it is reversible, and analysis beyond the constraints is procrastination.
- **One-way** — data model, wire format, public API shape, vendor lock, auth model,
  cryptography, on-disk format, anything a client caches. These get the full table, an ADR,
  and a second reviewer before implementation.

The gate exists to spend the analysis where undoing is expensive. Both failures are real:
over-analysing a reversible change and waving through an irreversible one.

## Procedure

1. **Write the constraints down, with units**: peak RPS, p95 budget, data volume now and in
   a year, team size, deploy cadence, monthly budget, compliance constraints. Anything
   without a number becomes a labelled assumption.
2. **Enumerate at least two options that could ship.** Include "do nothing" or "keep the
   current design" when it is viable — it is the honest baseline.
3. **Score each option on the five axes**, weighted for this case. State the weights; a
   neutral weighting is a refusal to decide.
4. **Find the irreversible part** (schema, wire format, vendor lock, public URL) and spend
   the analysis there. Everything else is a reversible guess and deserves less ink.
5. **Pick one option** and give every rejected option a one-line rejection reason. "Also
   fine" is not a reason.
6. **Name the deciding constraint.** If no single constraint decided it, the decision is
   preference — say so instead of fake rigour.
7. **Record the revisit trigger**: the measurement or event that would flip the choice
   ("if p95 > 400 ms at 200 rps, move to the queue").
8. **Write the ADR stub** while it is fresh: context, options, decision, consequences.

## Pitfalls

- **Invented benchmarks.** If you did not measure, write "unmeasured" and mark the risk; a
  fabricated p95 destroys the whole document's credibility.
- **Four options when two suffice.** More options is not more rigour, it is more reading.
- **Choosing on preference and back-filling criteria.** The tell: every axis happens to
  favour the option you already liked.
- **Ignoring rollback.** An option that cannot be undone needs a contingency plan, not a
  confidence score.
- **Inverting the gate.** Treating a reversible choice as permanent is analysis paralysis;
  treating an irreversible one as a detail is how a schema gets shipped by accident. Name the
  door first, then decide how much analysis it deserves.
- **Costing only the happy path.** Ops cost is mostly failures: retries, queues, on-call.
- **Analysis without a deadline.** Timebox it; a decision late is a decision made by default.

## Verification

The recommendation names one constraint that decided it, every rejected option has a
reason, and the revisit trigger is a number. If any of those is missing, the analysis is
not finished.
