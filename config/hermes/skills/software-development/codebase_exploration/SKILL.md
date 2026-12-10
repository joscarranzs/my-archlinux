---
name: codebase_exploration
description: Use when mapping an unfamiliar repo before changing it.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Codebase, Navigation, AST, Context-Budget]
    category: software-development
    requires_toolsets: [terminal, file]
---

# Codebase exploration

Builds a map of a repo you have not read: entry points, module graph, data flow, the
conventions that bind edits. Read-only — it never edits, reviews quality, or explains the
business. The point is to spend context on edges and symbols instead of whole files.

## When to Use

- "explora este repo", "dónde está X", "antes de tocar Y", "por dónde empiezo"
- First task in a repo (or in a package you have never opened).
- A stack trace or a grep hit points at a file whose role you cannot state in one sentence.
- Before `system_decomposition` on an unfamiliar codebase.

## Prerequisites

- `rg` on PATH; `python3` for the stdlib AST mapper (`scripts/repo_map.py`).
- Nothing is installed for this: no tree-sitter, no ctags, no index server.

## How to Run

```text
/codebase-exploration map ~/path/to/repo and find where authorization is enforced
```

## Quick Reference

| Need | Command |
|---|---|
| Size it | `git -C <repo> ls-files \| wc -l` |
| Languages | `git -C <repo> ls-files \| sed 's/.*\.//' \| sort \| uniq -c \| sort -rn \| head` |
| Entry points | `rg -n "__main__\|console_scripts\|def main\|func main\|app.listen" <repo>` |
| Symbols only | `rg -n "^(def\|class\|export (function\|const)\|fn )" <file>` |
| Call sites | `rg -n "\\b<name>\\(" <repo>` |
| Import graph | `python3 scripts/repo_map.py <repo> --imports` |
| Conventions | `git -C <repo> ls-files \| rg "(pyproject\|package.json\|tsconfig\|eslintrc\|ruff\|Makefile\|justfile\|Dockerfile)"` |

## Procedure

1. **Size before reading.** Tracked file count, top extensions, total LOC. A 20-file repo
   is read whole; a 20k-file repo is never read whole.
2. **Read the edges.** README, manifest (`pyproject.toml` / `package.json` / `go.mod`),
   CI config, Dockerfile, justfile. They declare how the repo is built, run and gated.
3. **Find the entry points**, pick one, and follow a single request end to end. One traced
   path beats ten skimmed files.
4. **Map the modules** with `repo_map.py`: per top-level package, its files, LOC and
   internal imports. Read the map from disk; do not paste the whole thing into the reply.
5. **Search, then read a window.** `rg -l "<symbol>"` first, then `read_file` with `offset`
   and `limit` around the hit. Never load a 2000-line file to answer one question.
6. **Read the tests** — they are the executable spec of intended behavior.
7. **Read the conventions** (formatter, linter, error-handling pattern, naming). They bind
   every later edit; `idiomatic_code_generation` depends on this step.
8. **Report the map**: one line per package (role, depends on), plus the three files that
   matter for the task. State what you did not read.

## Pitfalls

- **Reading whole files instead of windows.** The failure mode is a fat context and a
  shallow answer.
- **Counting vendor and generated trees.** `node_modules`, `.venv`, `dist`, `__pycache__`
  inflate every metric; always start from `git ls-files`.
- **A grep hit is not a dependency.** Check the file's imports, not text matches elsewhere.
- **Docs drift.** When README and tests disagree, the tests win; say so in the map.
- **Symbol search needs the right pattern per language** — `def`/`class` for Python,
  `function`/`const` for JS, `fn`/`struct` for Rust. A wrong pattern returns zero hits and
  looks like "not implemented".

## Verification

```text
python3 <skill_dir>/scripts/repo_map.py <repo> --imports
```

Prints every top-level package with file count, LOC and resolved internal imports, and
exits 0. The map you wrote must name each of those packages.
