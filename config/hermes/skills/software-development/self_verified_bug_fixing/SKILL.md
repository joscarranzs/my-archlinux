---
name: self_verified_bug_fixing
description: Use when applying the minimal fix and re-running the tests.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Debugging, Testing, Regression, Patching]
    related_skills: [automated_bug_reproduction, autonomous_root_cause_investigation, code_refactoring]
---

# Self-Verified Bug Fixing

Applies the smallest patch that removes the confirmed root cause, then proves it with the reproduction test and the existing suite until everything passes and nothing else broke. Expects a failing reproduction (`automated_bug_reproduction`) or a verified cause (`autonomous_root_cause_investigation`); style-only cleanup belongs to `code_refactoring`.

## When to Use

- A reproduction test is red and the root cause is known: patch it and verify.
- The user asks to fix a bug with proof the suite still passes.
- A small correction whose blast radius must be checked across the project.

Don't use for: symptoms whose cause is unknown (investigate first); changes that alter public behaviour by design.

## Prerequisites

A failing test that reproduces the bug (or a command showing the symptom) and a known baseline for the rest of the suite. The project's full verification commands from CI config or manifests: tests, type checker, linter, build.

## How to Run

Run the red test → patch the cause → red test turns green → related tests → full suite and gates → review the diff for minimality. Checklist in `references/verification-checklist.md`; record in `templates/fix-record.md`.

## Procedure

1. **Confirm the baseline.** The reproduction test fails for the bug's reason and the rest of the suite passes before you edit; if anything was already red, list it now so you can tell it apart later.
2. **Patch the root cause, not the caller.** Change the line where the invariant breaks; if a boundary accepts bad data, fix that boundary. Prefer one condition, one conversion, one guard over a new layer.
3. **Stay minimal.** No drive-by refactors, formatting churn, renames or new dependencies; the patch should be reviewable at a glance. If the fix needs restructuring, do that as a separate refactoring step first.
4. **Run the reproduction test.** It must pass without edits to its assertions; if it fails, the patch is wrong or incomplete — narrow it. Never weaken or delete the test to get green.
5. **Run related tests, then the full suite.** Module tests first, then the whole verification set (unit, integration, type check, lint, build) via `terminal`. A new failure is a regression: read it and decide whether the patch or the baseline assumption is wrong.
6. **Check blast radius beyond tests.** Search call sites of the changed function with `search_files`; confirm signatures, serialized output and error messages other code depends on are unchanged or migrated together. For data or schema changes, confirm existing data still loads.
7. **Add an edge case only when the same cause has a sibling path.** Otherwise leave the suite as is; extra speculative tests are not part of a bug fix.
8. **Clean up and record.** Remove probes and debug output; keep the reproduction test in the suite; fill `templates/fix-record.md`; commit as `fix(<scope>): <what changed>`.

## Pitfalls

- Green achieved by editing assertions, mocking the bug away or wrapping the call in `try/except` is not a fix.
- Broad exception handling hides the defect and changes error semantics; catch only where it belongs.
- A fix that silently changes return types, error text or ordering can break callers without a failing test; check call sites.
- Never skip the full suite on "it is a one-liner": small edits break neighbours.
- If the suite was already red, report current versus pre-existing failures instead of claiming green.
- A fix that needs `--no-verify`, disabled checks or skipped hooks is suspect by default.

## Verification

The reproduction test fails before and passes after the patch, the full suite and project gates pass (or pre-existing failures are reported unchanged), production code changed only where the fix lives, and call-site review found no broken contract.
