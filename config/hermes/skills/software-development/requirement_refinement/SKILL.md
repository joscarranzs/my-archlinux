---
name: requirement_refinement
description: Use when a request needs framing, scoping and a test.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Requirements, Spec, Edge-Cases, Acceptance]
    category: software-development
    requires_toolsets: [file]
---

# Requirement refinement

Reframes the request before specifying it: challenges the premise, cuts the scope to the
20% that pays, then writes a spec you can test against — one goal sentence, explicit
non-goals, the edge cases that apply, executable acceptance criteria, at most three open
questions. It does not design the solution (`system_decomposition`) and does not estimate.

## When to Use

- "haz que funcione mejor", "añade X", "arregla el bug de Y" without reproduction steps
- The request implies a behavior but names no output, no boundary, no failure mode.
- Before any change that touches stored data, auth, money, or an external contract.
- A previous attempt was rejected with "no era eso".

## Prerequisites

- None. The output is a block of markdown you paste into the task or the issue.

## How to Run

```text
/requirement-refinement spec the "export to CSV" request before I touch the report module
```

## Quick Reference

| Field | Must contain |
|---|---|
| Premise | The problem as stated, and whether the requested solution is the right answer to it |
| Scope | Must / should / could — with the could list explicitly deferred |
| Goal | One sentence, user-domain words, no implementation |
| Non-goals | What this will not do, explicitly |
| Inputs / outputs | Shape, type, size, encoding, where it lands |
| Edge cases | Only the applicable rows of the table below |
| Acceptance | One executable check per line |
| Questions | Max 3, each with the default you would take |

Edge-case table to walk, dropping the rows that cannot happen: empty, null/missing,
one vs many, very large, duplicate, concurrent writers, unicode, timezone/DST, offline or
timeout, permission denied, partial failure, retry after success, migration of old data,
rollback.

## Procedure

1. **Question the premise before specifying.** Three questions, answered out loud: is the
   requested solution the right answer to the stated problem? what happens if we do nothing?
   what is the smallest thing that would prove value? A well-specified wrong solution is the
   most expensive artifact in software. If the answer changes the ask, say so before writing
   a spec.
2. **Restate the goal in one sentence**, in the user's terms. If you cannot, ask — that is
   question number one and the only blocker.
3. **Cut the scope (80/20).** Rank every requirement must / should / could, and ship the must
   set that produces the core value; the rest is deferred by name, not silently dropped.
   Over-engineering vetoes to apply now: an abstraction with one caller, a config flag for one
   value, a queue for one consumer, a service for one endpoint, a migration for data that can
   simply be re-imported.
4. **Write the non-goals.** Three lines is enough. This is what stops scope creep and the
   "while you are there" rework.
5. **Walk the edge-case table** and keep only the rows that are possible here. Each kept
   row gets the expected behavior, not just a label.
6. **Write acceptance criteria as checks.** Each must be observable from outside: a
   command, a response body, a row in a table, an exit code. "Works correctly" and "is
   robust" are not criteria; delete them.
7. **Surface unknowns.** Maximum three questions, each with "if you don't answer I'll do
   <default>". Never stall on trivia; pick the reversible option and say so.
8. **Confirm before building** when the change is destructive, touches data, or costs more
   than a day. Otherwise state the spec and start.
9. **Hand the spec forward**: `system_decomposition` for structure,
   `tradeoff_analysis` for the choices it locks in, `test_driven_verification` for the
   checks that will prove each criterion.

## Pitfalls

- **Paraphrasing the request and calling it a spec.** If no line can fail, it is not a spec.
- **Criteria a human must judge.** "Looks good", "is intuitive", "performs well" — replace
  with a number or a command.
- **Forgetting who is allowed.** Every read/write path needs an actor: anonymous, user,
  admin, service. Missing authorization is a requirement bug, not a code-review finding.
- **No migration or rollback story** for schema changes. Old rows exist; say what happens.
- **Over-specifying the implementation** so the spec becomes a design nobody can change.
- **Accepting the requested solution as the problem.** The premise is the cheapest thing to
  challenge and the most expensive to get wrong; a spec for the wrong feature is worse than
  no spec.
- **Gold-plating the must set.** If a deferred item can ship a week later without a rewrite,
  it is not must — move it to the could list and say when it comes.
- **Asking ten questions.** Three, with defaults, converts better than a questionnaire.

## Verification

Re-read the spec and delete every line that is not observable. Then:

```text
grep -c "^- \[ \]" spec.md     # one checkbox per acceptance criterion
```

Each remaining criterion must map to a command or assertion you can run today.
