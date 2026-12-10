---
name: code_review_and_critique
description: Use when reviewing a diff before it lands.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Code-Review, Diff, Regressions, Critique]
    category: software-development
    requires_toolsets: [terminal, file]
---

# Code review and critique

Reviews a diff for correctness, data loss, regressions and legibility, in that order, with
`file:line` evidence and a concrete fix per finding. It does not rewrite the change, nitpick
what a formatter owns, or approve anything it has not read.

## When to Use

- "revisa este diff", "mira mi PR", "qué te parece este cambio"
- Before pushing the last commit, or before merging someone else's branch.
- A change is large enough that "looks fine" is not credible.
- After `root_cause_debugging`: a fix deserves the same scrutiny as a feature.

## Prerequisites

- The diff and its context: `git -C <repo> diff <base>...HEAD`, plus the changed files.
- The baseline: what the code did before (`git show <base>:<path>`), not only the after.

## How to Run

```text
/code-review-and-critique review my diff against origin/development
```

## Quick Reference

| Pass | Question |
|---|---|
| 1. Intent | Can I state what this diff does in one sentence? If not, it is too big |
| 2. Correctness | Does it do that, on every path, including errors? |
| 3. Data | Can it lose, corrupt, or duplicate a row/message/file? |
| 4. Boundaries | New input, new endpoint, new dependency: validated, authorized, pinned? |
| 5. Tests | Do they fail without the change, and cover the failure paths? |
| 6. Legibility | Names, dead code, leftover debug, comment that lies |
| 7. Perf | Only with a number or a hot loop; not as a hobby |

## Procedure

1. **Read the diff end to end before writing any finding.** Reviews that start at line one
   miss the structural problem.
2. **State the intent in one sentence.** If you cannot, the finding is "the change mixes N
   concerns" — that is a legitimate review comment.
3. **Walk the failure paths**: exception branches, retries, partial writes, empty results,
   timeouts, concurrent writers. Most regressions live where nobody tested.
4. **Check the tests against the code**: does a test fail if you revert a hunk? If no test
   would catch it, say which behavior is unprotected.
5. **Check what the diff does not show**: migrations and their rollback, config flags added
   but not documented, a dependency bumped without a lockfile change, an API field removed.
6. **Order findings by severity**, each with `file:line`, what breaks, why, and the smallest
   fix. Blocking vs non-blocking must be explicit:
   ```text
   [blocking] worker.py:88 — retries the whole batch after one failure, so a
              poison message duplicates every good row. Fix: retry per message,
              or record the offset before the write.
   [nit]      api.py:12 — name `d` → `deadline` (non-blocking).
   ```
7. **Praise the non-obvious good decision** in one line when there is one; it calibrates the
   rest of the review.
8. **Verify claims** you are about to block on: reproduce the bug or run the test. A review
   finding that is wrong costs more than a missed nit.
9. **Verdict**: approve, approve with nits, or request changes — plus the one thing to fix
   first.

## Pitfalls

- **Style nits when a formatter exists.** The machine owns formatting; block on behavior.
- **Reviewing the diff only.** The missing test, the unupdated migration, and the stale
  caller live outside it.
- **Vague findings** ("this is confusing") without a replacement suggestion.
- **Rubber-stamping big diffs.** Size itself is a finding: 600 lines mixing refactor and
  behavior cannot be reviewed properly.
- **Performance opinions without measurement** on code that runs once at startup.
- **Approving code you did not run.** If the change is runnable, run it.
- **Blocking on preference.** Say "I'd prefer X" when it is taste, and let it go.

## Verification

```text
git -C <repo> diff --stat <base>...HEAD && git -C <repo> diff <base>...HEAD | rg '^\+.*(print\(|console\.log|TODO|FIXME|debugger)'
```

Every finding in the review has a path and a line, every blocking item has a suggested fix,
and leftover debug statements are either reported or absent.
