---
name: clean-code
description: "Use when writing or rewriting code anyone must maintain."
version: 1.1.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [code-quality, refactoring, naming, maintainability, technical-debt]
    category: software-development
    related_skills: [code-review, software-testing, project-engineering]
---

# Clean code

Readable beats clever. Maintainable beats dense. The measure is not how it looks
to the author today, but how fast the next reader can change it without breaking
it — including you in six months, with no memory of why.

**Purpose.** Code that stays comprehensible, maintainable and scalable for any
developer who touches it later: fewer defects introduced per change, less
technical debt per feature, and a lower cost and time to evolve the project.
Every rule below serves that, not elegance for its own sake — prettiness that
costs a day is a bad trade; clarity that saves an hour a month for two years is
an excellent one.

## When to Use

- Writing a new function, module or file.
- Rewriting, refactoring or "just cleaning up" existing code.
- Any moment you are about to write a comment that explains *what* the code does:
  that is a rename request in disguise.

Out of scope here, and covered elsewhere: judging someone's diff (`code-review`),
proving behaviour (`software-testing`), and the debt economy of a whole project
(`project-engineering`). This skill is the code itself.

## The four laws

1. **Names carry the meaning.** If a comment is needed to explain a name, the name
   is wrong. Cost of renaming: minutes. Cost of a misleading name: forever.
2. **One function, one job, one reason to change.** Uniform level of abstraction,
   nesting <= 2, guard clauses instead of pyramids.
3. **Duplication is debt — of knowledge, not of text.** Two identical lines that
   change for different reasons are not duplication. The third copy is.
4. **Style is not a preference.** Match the file you are in; automate everything a
   machine can check instead of arguing in review.

## Route

| Task | Read |
| --- | --- |
| Name a variable, function, type, file or module | `references/naming.md` |
| Split a function; shape parameters; handle errors | `references/functions.md` |
| Remove duplication; draw module boundaries; dead code | `references/structure.md` |
| Rewrite existing code without changing behaviour | `references/refactoring.md` |
| Review a diff for readability | `references/review-checklist.md` |
| Enforce formatting and linting (read-only) | `scripts/style-check.sh <repo>` |

## Order of operations, new code

1. Write the call site first: the function you *wish* existed, with the name that
   reads well in the caller. The signature falls out of that, not the reverse.
2. Write the ugly body. Get it correct.
3. Now clean it: rename, extract the concepts that earned a name, add guards.
4. Delete every line that is not needed: dead branches, unused params, defensive
   checks for impossible states, abstraction with one implementation.
5. Run the style gate, then the tests. Correct and readable is done; "clever and
   passing" is not.

## Rewriting existing code

The full loop lives in `references/refactoring.md`. Non-negotiables:

- **Pin behaviour before touching structure**: tests, or a captured golden output
  for a fixed input. No baseline, no refactor — say so instead of guessing.
- **One kind of change per commit.** Moving code and changing behaviour in the
  same diff makes both unreviewable and the bisect useless.
- **Delete, don't comment out.** Git is the archive.
- **Stop at the smallest change that satisfies the task.** The rest is a pending,
  not an unrequested rewrite buried in a feature diff.

## Smells that justify a rewrite, and the standard fix

| Smell | Fix |
| --- | --- |
| Function needs "and" to describe it | Split by responsibility |
| Nesting deeper than 2 levels | Guard clauses, early return |
| Same knowledge in three places | One owner, called three times |
| Boolean parameter steering the body | Two functions, or an explicit mode type |
| Flag argument plus divergent branches | Polymorphism or a lookup table, not more `if`s |
| `getX` hits the network, DB or disk | Rename to `fetchX` / `loadX` |
| Wrapper that only forwards calls | Delete it, or make it add something |
| Comment restating the code | Rename the code |
| Dead code, `// removed` breadcrumbs, debug prints | Delete |
| 600-line file with no obvious owner | Split by feature, not by layer |

## Failing modes to avoid

- **Refactoring without a baseline.** "It still compiles" is not "it still works".
- **Premature abstraction.** An interface, factory or layer created for one
  implementation costs more than the duplication it prevents.
- **Beauty rewrite.** A whole-file reformat inside a logic change hides the change,
  breaks blame and guarantees a conflict.
- **Comments as duct tape.** Prose documenting a wrong structure is a receipt for
  a structure nobody dared to fix.
- **Consistency by decree.** A new pattern used in one file is a dialect. Either
  match the neighbours or migrate them in the same series.
- **Verbosity as safety net.** `try/catch` that swallows, `if (x != null)` for a
  value that cannot be null: noise that hides the real contract.

## Definition of done

- A reader gets the intent from the call site alone, without opening the callee.
- The longest function fits on one screen; the deepest nesting is two.
- No duplicated knowledge, no dead code, no unused exports.
- Formatter and linter clean, tests green, and the behaviour baseline unchanged
  when the change was a rewrite.
