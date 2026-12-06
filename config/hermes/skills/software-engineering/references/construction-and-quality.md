# Construction and quality

SWEBOK v4 KA4 (Construction) and KA12 (Quality). Construction is writing code that a
machine runs and a human maintains. Quality is the set of properties that decide how much
the next change costs.

Code-level rules — naming, function shape, duplication, module structure — live in the
`clean-code` skill. This file is the process around them: review, automation, and how
quality is decided rather than argued.

## Code review

Google's engineering practices define the standard precisely: **approve once the change
definitely improves the overall code health of the system, even if it is not perfect.**
There is no perfect code, only better code; a review that blocks for polish costs more than
the polish is worth. Nit-level remarks are prefixed `Nit:` and must not gate a merge.

What to look at, in that order (same guide):

1. **Design** — does this belong here, does it integrate with the system, is now the right
   time?
2. **Functionality** — does it do what was intended, and is that good for its users?
3. **Complexity** — could it be simpler; is it over-engineered for a future nobody
   ordered?
4. **Tests** — correct, well-designed, and in the same change as the code (except
   emergencies).
5. **Naming**, **comments**, **style**, **documentation**.

Practical rules for a solo author reviewing other people's changes (or your own before
pushing):

- Review the **diff in the order of risk**, not alphabetically: data and security first,
  cosmetics last.
- Keep changes small enough to review in one sitting; a 2000-line diff gets rubber-stamped
  by everyone including you.
- Say **what to do**, not how bad it is. "This silently returns null on a missing row; the
  caller indexes it" is actionable; "this is bad" is not.
- Comment the code, never the author. One issue per comment, with the line quoted.

## Definition of Done

A change is done when all of these hold, and the list is short enough to be remembered:

- Acceptance criterion checked by a test or a recorded command.
- Tests added or updated; full suite green.
- Formatter and linter clean (automated, not manual).
- No dead code, debug output, commented-out blocks or `TODO` without a condition.
- Docs that would mislead someone are updated (README, ADR, runbook, `--help`).
- Deployed or explicitly parked with a note on where it stops.

## Automation beats convention

Every rule a machine can check should be checked by a machine, on every push, in under a
minute:

| Concern | Tool class | Honest check |
| --- | --- | --- |
| Formatting | formatter in check mode | `fmt --check` exits 0 |
| Style and likely bugs | linter, static analysis | zero new findings on the diff |
| Types | type checker | passes in strict mode on touched files |
| Dead code / unused exports | linter or a one-off audit | no unused public symbols |
| Secrets | secret scanner, pre-commit | no credential in the diff |
| Dependencies | vulnerability scanner | no known critical advisory |

`clean-code` ships `scripts/style-check.sh`, which runs the read-only formatter and linter
for the detected project type — reuse it instead of inventing another gate.

## Documentation that earns its keep

Four documents, each with a trigger:

- **README**: what this is, how to run it, how to test it. If a stranger cannot run it in
  ten minutes, this is broken.
- **ADR**: every expensive-to-reverse decision (`architecture-and-design.md`).
- **Runbook**: every operation that must be repeated under stress (deploy, restore, rotate a
  key) — steps, not prose.
- **Docstrings/API docs**: the contract of a public surface: inputs, outputs, errors,
  side effects.

Everything else is optional. A wiki nobody updates is a liability: it answers questions
confidently and wrongly.

## Static quality signals, read correctly

- **Cyclomatic complexity / function length**: a map of where the risky changes are, not a
  quota. Refactor where it hurts, not where the number is highest.
- **Duplication**: count duplicated *knowledge*, not lines (`clean-code`).
- **Churn × complexity**: files that change often and are complex are the real hotspots;
  a single `git log` per file is enough to find them.
- **Dependency direction**: imports that point the wrong way are architectural drift, even
  when every test is green.
- **Build time**: if the loop from change to feedback exceeds a coffee, developers batch
  changes and the feedback stops being feedback.

## Quality is a product property

ISO/IEC 25010:2023 defines nine product quality characteristics; code quality serves a few
of them (maintainability, reliability, security) and cannot compensate for missing ones
(functional suitability, performance, safety). Do not let a tidy codebase stand in as proof
that the product is any good; check the characteristic the user feels.

## Checklist

- [ ] Review looks at design, functionality, complexity and tests before style.
- [ ] Definition of Done is written and short.
- [ ] Formatter, linter, type checker and secret scan run automatically.
- [ ] README gets a stranger to a running instance.
- [ ] Operations that hurt have a runbook.
- [ ] Hotspots were chosen by churn × complexity, not by aesthetics.
