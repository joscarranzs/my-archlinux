---
name: rfc_and_design_doc_critique
description: Use when reviewing a design doc before any code exists.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [RFC, Design-Review, Architecture, ADR]
    category: engineering-leadership
    requires_toolsets: [file, terminal]
---

# RFC and design doc critique

Audits a design proposal as an artifact: what it decides, what it silently omits, what it
couples. The output is a verdict plus findings tied to sections — not a rewrite of the doc and
not a code review (there is no code yet).

## When to Use

- "revisa este RFC/diseño", "¿le ves agujeros?", "antes de que lo implementemos"
- A design crosses more than one team, one service, or one deploy boundary.
- The proposal touches a one-way door: data model, public API, vendor, auth.
- Before `system_decomposition` turns a doc into a change list.

## Prerequisites

- The document, its audience, and the deadline for the decision.
- The repository it will land in, to check the claims against the actual code.
- `tradeoff_analysis` when the doc is choosing between options, so the axes are comparable.

## How to Run

```text
/rfc-and-design-doc-critique review docs/rfc/0007-event-bus.md before the review meeting
```

## Quick Reference

| Section | What a review must find there |
|---|---|
| Problem | Evidence, not assertion: who hurts, how often, measured how |
| Alternatives | ≥2 real options, each with its rejection reason |
| Scope | Explicit non-goals; deferred work named |
| Data | Ownership, schema change, migration, who reads/writes |
| Coupling | What this forces on other services, and what it cannot change later |
| Failure | What happens when each dependency is down; blast radius |
| Rollout | Phases, flags, rollback trigger, kill switch owner |
| Operations | On-call cost, dashboards, alerts, runbook |
| Open questions | Who answers, by when — with a default if unanswered |

## Procedure

1. **Read the whole document before marking anything.** Margin notes written during the first
   pass optimise for the first page.
2. **State the decision it asks for** in one sentence, plus the deadline. A doc with no
   decision is a status update; say so and review it as one.
3. **Test the problem statement for evidence**: numbers, incidents, tickets, a measurement.
   "Users want X" without a source is the most expensive sentence in the document.
4. **Check the alternatives against `tradeoff_analysis`**: at least two that could ship, the
   rejected one with a reason. One option presented as a decision is a request for approval.
5. **Find the irreversible part** and concentrate the review there: schema, wire format,
   public API, vendor, auth model. Everything else can be revised later; that cannot.
6. **Trace the coupling**: what must change in other services, what new shared state appears,
   what contract consumers depend on. Hidden coupling is the debt this review exists to catch.
7. **Review the failure story**: one dependency down, one deploy bad, one tenant huge. If the
   doc assumes the happy path, that is the finding.
8. **Check rollout and rollback**: phases, flags, who flips, what number triggers it
   (`blast_radius_and_killswitch_design` is the standard to hold it to).
9. **Score each finding and tie it to a section**: `blocking` (cannot proceed), `should-fix`
   (before implementation), `note` (later). Verdict: approve / revise / reject, plus the one
   condition to proceed.
10. **Check the doc's own claims against the code** where cheap (`search_files` for the schema,
    the endpoint, the consumer). Invented current-state is the second most expensive sentence.

## Pitfalls

- **Reviewing prose.** Typos and structure are not findings; a missing failure mode is.
- **Absence blindness.** The most dangerous section is the one that does not exist — check the
  table above item by item and say "missing".
- **Asking for more detail instead of deciding.** A review that ends with "could you expand"
  transfers the work back and blocks the team.
- **Approving because it is well written.** Fluency is not correctness; the numbers decide.
- **Treating it as a code review.** Diff-level nits on a design doc bury the structural issue.
- **Missing the irreversible detail** in an appendix (a field type, a vendor default).
- **No owner or date on open questions**, so they resurface after implementation.

## Verification

Every section of the table is marked present, missing, or weak; every finding names its
section; the verdict is one of the three and carries a condition. If the reviewed doc has no
rollback line, the review cannot be an approval.
