---
name: code_generation
description: Use when creating functions or modules from requirements.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Code, Design, Python, Testing]
    related_skills: [code_refactoring, code_optimization]
---

# Code Generation

Builds new functions, modules or small structures from stated requirements, with an explicit contract and tests before the full implementation. Covers new code only; reshaping existing code is `code_refactoring`, and tuning its speed later is `code_optimization`.

## When to Use

- The user describes behaviour to add as a new function, module, command or data structure.
- A greenfield script, parser, endpoint or helper must be created from a spec.
- A stub exists and needs a complete, typed, documented implementation.

Don't use for: changing existing behaviour or shape; exploring an unknown repo before knowing where the code goes.

## Prerequisites

Read the repo conventions before writing: neighbouring files, package manifest (`pyproject.toml`, `package.json`), linter and type-checker config, test framework and how tests run. Reuse installed dependencies and stdlib before proposing new ones; check with `search_files` and `read_file`.

## How to Run

Clarify the contract, write the failing test, then the smallest implementation that passes; verify with the project's test, lint and type commands through the `terminal` tool.

## Procedure

1. **Restate the requirement as a contract.** Inputs, outputs, types, errors, edge cases and one concrete example; list what is out of scope. If a requirement is ambiguous, state the assumption rather than guessing silently (PEP 20: "refuse the temptation to guess"). See `references/design-checklist.md`.
2. **Choose the smallest structure.** Pure function before class, module before package, stdlib (`dataclasses`, `pathlib`, `itertools`, `functools`) before a dependency.
3. **Write the interface first.** Signature with type hints (PEP 484), an imperative one-line docstring ending in a period (PEP 257), body raising `NotImplementedError`. Start from `templates/function.py`.
4. **Write the tests next.** Happy path, each edge case from the contract and every error condition; they must fail against the stub. Keep them in the repo's test layout.
5. **Implement in small steps.** Straightforward explicit code; no hidden IO inside pure helpers; specific exception types raised, never swallowed; no dead branches. Run the tests after each step.
6. **Comment the why, not the what.** Non-obvious decisions get a comment; the docstring carries contract, arguments, return shape and exceptions.
7. **Run the gates.** Formatter, linter, type checker, tests, plus one end-to-end call of the new entry point; inspect `git diff` for stray files or debug prints.
8. **Report the contract.** What was added, the public signature, how it was verified, and any assumption or follow-up left open.

## Pitfalls

- Don't invent APIs, flags or config keys: check the installed version's docs or source first.
- A function that both computes and prints or writes is hard to test; split IO from logic.
- Copying a sibling's imports without checking the repo adds unused dependencies.
- Mutable default arguments (`def f(x=[])`) are shared across calls; default to `None`.
- Broad `except Exception: pass` hides failures; catch the narrow exception you can handle.
- If the test needs heavy mocking, the boundary between the new code and its surroundings is wrong.

## Verification

The new tests fail without the implementation and pass with it, the project's lint, type and test commands pass, and the public contract matches the requirement restated in step 1.
