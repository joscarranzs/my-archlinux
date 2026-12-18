---
name: code_refactoring
description: Use when renaming, splitting or simplifying existing code.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Refactoring, Readability, Testing]
    related_skills: [code_optimization, code_generation]
---

# Code Refactoring

Restructures existing code in small, behaviour-preserving steps — clearer names, shorter functions, less duplication — with tests green after each step. Does not add features and does not chase performance (`code_optimization`); writing new code is `code_generation`.

## When to Use

- The user asks to clean up, rename, simplify, split a long function, remove duplication or make code readable.
- Before adding a feature to tangled code: refactor first so the change becomes easy.
- A review flags names, nesting, magic numbers or a function doing several jobs.

Don't use for: behaviour changes, bug fixes or performance work — those get their own commits and skills.

## Prerequisites

A test suite, or characterization tests pinning current behaviour, that passes before starting. Run it first through the `terminal` tool; if none exists, write minimal tests around the code you are about to move. No tests means no refactor.

## How to Run

Run tests → apply one named refactoring → run tests again → commit. Repeat until the stated goal is met. Catalog mechanics and legacy-code notes are in `references/refactoring-catalog.md`.

## Quick Reference

| Smell | Refactoring |
| --- | --- |
| Unclear name | Rename Variable / Function / Class |
| Long function doing several things | Extract Function |
| Repeated fragment | Extract Function, call it twice |
| Long parameter list | Introduce Parameter Object |
| Nested conditionals | Guard clauses, early return |
| Magic number or string | Named constant |
| Function in the wrong module | Move Function |
| Dead code | Delete it after checking call sites |

## Procedure

1. **State the goal in one sentence.** For example "split `process_order` (120 lines) into validation, pricing and persistence". Any behaviour change you notice goes out of scope and into the report.
2. **Confirm a green baseline.** Tests or the exercise command pass before any edit; if they fail, record that first and do not start.
3. **Take one small step at a time.** One named refactoring per step, tests after each, one green commit per step so a regression reverts alone. See `references/refactoring-catalog.md` for the mechanics.
4. **Names carry intent.** `snake_case` functions and variables, `PascalCase` classes, `UPPER_CASE` constants (PEP 8); name the role the code plays, not its type; no abbreviations the project does not already use.
5. **Split and flatten.** Extract a function when a block needs a comment to explain it or has more than one job; guard clauses replace nesting; keep public signatures stable and update every call site in the same step if one must change.
6. **Delete what the refactor orphans.** Unused imports, helpers, parameters and branches; the tests prove nothing else referenced them.
7. **Verify the gates.** Tests, linter and type checker pass; the diff alters structure only — same outputs for the same inputs, same error types.
8. **Summarise the shape.** What moved, where, and which public surface stayed untouched.

## Pitfalls

- Refactoring without tests is rewriting; keep the suite green or do not move.
- Never mix refactoring and behaviour change in one commit or PR; reviewers and bisect need them apart.
- Renaming a public API breaks importers; check call sites and the deprecation policy first.
- An abstraction with a single caller is not simpler; wait for the second use.
- Formatting-only changes over a large file bury the real diff; do them separately.
- Refactoring is not a performance strategy; if time is the goal, measure first with `code_optimization`.

## Verification

The test suite passes before and after every step, the diff changes structure only (same public behaviour and outputs), and each commit is one named refactoring.
