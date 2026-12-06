# Maintenance and evolution

Most of the money in software is spent changing code that already works without breaking it.
SWEBOK v4 treats maintenance (KA7) and configuration management (KA8) as first-class, and so
should a plan: a project that ships without an evolution plan has shipped a liability.

## Technical debt, as Cunningham meant it

Code that does not match your current understanding of the problem makes every later change
stumble, and **that stumbling is the interest**. Borrowing is legitimate — ship to learn — but
refactoring to reflect what you learned is the repayment. A program that only gains features
and is never reorganised ends up containing no understanding of itself, and all progress goes
to interest.

Fowler's operating rules:

- **Interest is paid per change**, not over time: cruft in a module you never touch costs
  nothing; cruft in a hot module is crippling.
- **Pay the principal gradually**, in the areas you modify. A "debt sprint" is the least
  effective way to spend the same hours.
- **The metaphor is routinely used to justify neglect.** Debt to go faster only works while the
  interest stays small; teams hit the cliff in weeks, not months.

So: no global debt counter, no guilt. Track it where it bites — churn × complexity — and fix it
while you are already in the file.

## Refactoring under control

A refactoring changes structure with **no change in behaviour**, under a baseline that proves
it. The full loop lives in the `clean-code` skill, in its refactoring reference. Evolution-
specific rules:

- **Branch by abstraction** for wide changes: introduce a seam, migrate callers one at a time,
  delete the old path when the last caller leaves.
- **Strangler Fig** for replacing a system: new implementation behind the same boundary, route
  incrementally, retire the old when it has no callers. It beats the big rewrite, which throws
  away the specification embodied in the old code.
- **Expand / migrate / contract** for schemas and APIs: add the new shape, write both, backfill,
  switch reads, then remove the old. Never a breaking change in one step on data you cannot
  lose.
- Refactor **for the change you are about to make**, in a commit separate from the behaviour
  change.

## Legacy

1. **Pin current behaviour** with characterization tests, oddities included.
2. **Find or create a seam** (extract function, inject a parameter, wrap the call).
3. **Change one thing** behind the seam, verify against the pinned behaviour.
4. **Delete** the old path the moment it has no callers.

Legacy bugs are pinned features until a deliberate decision changes them.

## Versioning and configuration management

- **SemVer 2.0.0**: `MAJOR.MINOR.PATCH` — MAJOR on incompatible API change, MINOR on
  backward-compatible functionality, PATCH on backward-compatible fixes. Pre-release and build
  metadata are the documented extensions.
- **Deprecation policy**: announce, keep working for a stated window, warn at runtime, then
  remove. Silent removal teaches consumers to pin old versions forever.
- **Everything as code, in one repo**: application, infrastructure, migrations, config schema,
  runbooks. If it lives only in a console, it cannot be reviewed, restored or recreated.
- **Tags are the release record**; the artefact must be identifiable from tag + commit sha.
- **Backups are real when restored.** A dated restore drill is the only evidence.

## Migrations and data

- Forward-only, numbered, committed with the code that needs them. Never edit a migration that
  has run somewhere; add the next one.
- Plan the rollback of the **data**, not only the binary: a deploy that can be reverted but
  writes an irreversible schema change is not reversible.
- Delete data only through an explicit, delayed, auditable path.

## Deleting your own work

A project accumulates dead ends: abandoned modules, half-migrations, unused flags. Delete on a
schedule, in their own commit, with the reason in the message. The repository is not an
archive; git is.

## Checklist

- [ ] The hot module (churn × complexity) is known and debt is paid there first.
- [ ] Every refactor carries a baseline proving behaviour unchanged.
- [ ] Wide changes go through abstraction or strangler, never a flag day.
- [ ] Versioning scheme, tag per release, deprecation window.
- [ ] The environment can be recreated from the repo alone.
- [ ] A restore from backup has been performed recently.
