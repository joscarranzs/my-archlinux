---
name: idiomatic_code_generation
description: Use when writing code that must match the repo's style.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Code-Style, Linters, Refactoring, Conventions]
    category: software-development
    requires_toolsets: [terminal, file]
---

# Idiomatic code generation

Writes code that looks like the file it lands in: same naming, same error handling, same
imports order, same test shape, and it passes the repo's own formatter, linter and type
checker before claiming done. It does not invent conventions the repo has no evidence for.

## When to Use

- "implementa X", "arregla esto", "refactoriza Y" inside an existing repo
- The first edit in a new repo (read its conventions first).
- Code was rejected as "no sigue el estilo" or the linter failed after the change.
- Adding a dependency, endpoint, CLI flag, or migration — each has a local pattern to copy.

## Prerequisites

- The repo's gates discovered, not assumed:
  `git -C <repo> ls-files | rg '(pyproject\.toml|setup.cfg|tox.ini|\.eslintrc|eslint\.config|tsconfig|ruff\.toml|\.prettierrc|Makefile|justfile)'`
- Formatters are not installed globally on this box (no `ruff`, `eslint`, `prettier` on PATH):
  run the repo's own command, `uv run <tool>`, or `pnpm exec <tool>`.

## How to Run

```text
/idiomatic-code-generation add the retry counter to the webhook worker
```

## Quick Reference

| Gate | Typical command |
|---|---|
| Format | `uv run ruff format .` / `pnpm exec prettier --write <paths>` |
| Lint | `uv run ruff check .` / `pnpm exec eslint <paths>` |
| Types | `uv run mypy <pkg>` / `pnpm exec tsc --noEmit` |
| Tests | see `test_driven_verification` |
| Repo task runner | `just <recipe>` or `make <target>` when a justfile/Makefile exists |

## Procedure

1. **Read two neighbours before writing one line**: the closest existing implementation of
   the same thing and its test. Copy their shape, not just their style.
2. **Read the config, not the blog.** Formatter/linter config, target version, strictness
   flags, and any `# noqa`/`eslint-disable` policy in the repo.
3. **Match the local idioms**: error handling (exceptions vs result values), logging (
   logger name, structured fields), imports order, docstring style, naming for tests.
4. **Write the smallest diff that satisfies the criterion.** No drive-by renames, no reformat
   of untouched lines — that buries the real change in review.
5. **No new dependency without asking.** Once allowed, add it the repo's way (lockfile
   updated with the repo's package manager, pinned like its neighbours).
6. **Run the gates in order**: format → lint → types → tests. Fix what they report; do not
   silence a new error with a disable comment unless the repo already does it there.
7. **Report**: files touched, the commands run with their real output, and anything the
   gates could not check.

## Pitfalls

- **Forms of "clean code" from memory.** The repo's linter wins over your taste, always.
- **Reformatting untouched code** turns a 10-line fix into a 400-line diff and hides bugs.
- **Disabling the rule instead of reading it.** A new `# noqa` on a security or typing rule is
  a review rejection; fix the code or ask.
- **Inventing an API.** If the flag/function is not in the source you read, it does not
  exist — verify with `search_files` before using it.
- **Green locally, red in CI.** CI often runs the full matrix (older Python, strict mode)
  and the full test suite, not just the file you ran.
- **Copying a bad neighbour.** Two existing wrong call sites do not make the third right.

## Verification

```text
uv run ruff check . && uv run ruff format --check . && uv run mypy <pkg>
```

Substitute the repo's own commands. Exit 0 with no new warnings, and `git diff --stat`
shows only files the task required.
