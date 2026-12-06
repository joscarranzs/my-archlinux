# Maintenance and evolution

SWEBOK v4 KA7 (Maintenance) and KA8 (Configuration Management). Most of the money in
software is spent here: changing code that already works, without breaking it.

## Technical debt, as Cunningham meant it

Ward Cunningham coined the metaphor for financial software: code that does not match your
current understanding of the problem makes every later change stumble, **and that stumbling
is the interest**. Borrowing is legitimate — ship to learn — but the loan is repaid by
refactoring to reflect what you learned. A program that only ever gains features and is
never reorganised ends up containing no understanding of itself, and all progress goes to
interest.

Fowler's refinement is the operating rule:

- **Interest is paid per change**, not over time: cruft in a module you never touch costs
  you nothing. Cruft in a hot module is crippling.
- **Pay the principal down gradually**, in the areas you modify. A big-bang "debt sprint"
  is the least effective way to spend the same hours.
- **The metaphor is used to justify neglect far too often.** Taking debt to go faster only
  works while the interest stays small; teams hit the cliff in weeks, not months.

So: no global debt counter, no guilt. Track it where it bites — churn × complexity — and
fix it when you are already in the file.

## Refactoring

A refactoring is a change to structure with **no change in behaviour**, under a baseline
that proves it. The full loop (baseline, small steps, one kind of move per commit, when a
rewrite is justified) is in the `clean-code` skill, `references/refactoring.md`.

Evolution-specific rules:

- **Branch by abstraction** for wide changes: introduce a seam, migrate callers one at a
  time, delete the old path when the last caller leaves.
- **Strangler Fig** (Fowler) for replacing a system: put the new implementation behind the
  same boundary, route traffic incrementally, retire the old code when it has no callers.
  This is the alternative to the big rewrite, which loses the specification embodied in the
  old code and usually ships late.
- **Expand / migrate / contract** for schemas and APIs: add the new shape, write both,
  backfill, switch reads, then remove the old. Never make a breaking change in one step on
  data you cannot lose.
- **Refactor for the change you are about to make**, not for an abstract ideal. Opportunistic
  cleanup inside a feature change is how debt actually gets paid, provided it does not
  bury the behavioural diff (keep them in separate commits).

## Legacy code

Legacy is code that works and nobody dares touch. The way in is always the same:

1. **Pin the current behaviour** with characterization tests, weird parts included.
2. **Find the seam** where you can substitute a dependency or a branch (extract function,
   inject a parameter, wrap the call).
3. **Change one thing** behind that seam, verify against the pinned behaviour.
4. **Delete** the old path the moment it has no callers.

Legacy bugs are pinned features until a deliberate decision changes them, because other
code and users may depend on the oddity.

## Versioning and configuration management

- **SemVer 2.0.0** for anything with consumers: `MAJOR.MINOR.PATCH` — bump MAJOR on
  incompatible API changes, MINOR on backward-compatible functionality, PATCH on
  backward-compatible fixes. Pre-release and build metadata are the documented extensions.
- **Deprecation policy**: announce, keep working for a stated window, warn at runtime, then
  remove. Silent removal is how consumers learn to pin old versions forever.
- **Everything as code, in one repo**: application, infrastructure, migrations, config
  schema, runbooks. If it lives only in a console, it cannot be reviewed, restored or
  recreated.
- **Tags are the release record.** The artefact deployed to production must be identifiable
  from a tag and a commit sha; "whatever was on the branch that Tuesday" is not a version.
- **Backups are only real when restored.** A restore drill with a date is the only evidence.

## Migrations and data

- Forward-only, numbered, committed with the code that needs them.
- Never edit a migration that has run somewhere; add the next one.
- Plan the rollback of the *data*, not only of the binary: a deploy that can be reverted but
  writes an irreversible schema change is not reversible.
- Delete data only through an explicit, delayed, auditable path.

## Deprecating your own work

A solo project accumulates dead ends: abandoned modules, half-migrations, unused flags.
Delete on a schedule, in a commit of its own, and record the reason in the message. The
repository is not an archive — git is.

## Checklist

- [ ] Is the hot module (churn × complexity) known, and is debt paid there first?
- [ ] Does every refactor carry a baseline that proves behaviour unchanged?
- [ ] Are wide changes done by branch-by-abstraction or strangler, never a flag day?
- [ ] Is there a versioning scheme, a tag per release and a deprecation window?
- [ ] Can the environment be recreated from the repo alone?
- [ ] Has a restore from backup been performed recently, on purpose?
