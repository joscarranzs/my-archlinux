# Contract and layout checklist

## Contract to write before code

- Name in the project's vocabulary; what it does in one imperative sentence.
- Inputs: names, types, ranges, optionality, defaults.
- Output: type and shape, including what comes back for empty input.
- Errors: which exception type for which invalid state, raised not printed.
- Side effects: files, network, global state — or explicitly none (pure).
- One worked example: input → output.
- Out of scope: what this function will not do.

If a requirement is ambiguous, pick the assumption, state it, move on; never encode guesses silently (PEP 20: "refuse the temptation to guess").

## Choose the smallest structure

1. Pure function.
2. Module with a few functions and one public surface.
3. Class only when state, invariants or polymorphism need it (`dataclass` for plain data).
4. Package when several modules share a concern; keep imports one direction.
5. Standard library first: `pathlib`, `dataclasses`, `itertools`, `functools`, `collections`, `json`, `argparse`. Add a dependency only when stdlib cannot do it.

## Naming and layout (PEP 8 / PEP 257)

| Item | Convention |
| --- | --- |
| function, variable | `snake_case` |
| class, exception, dataclass | `PascalCase` |
| constant | `UPPER_CASE` |
| module / package | short lowercase; package names without underscores |
| private helper | leading underscore `_name` |
| imports | top of file: stdlib, blank line, third-party, blank line, local; one per line |

- 4 spaces per level; lines ≤ 79 chars (PEP 8 allows up to 99 for a team that agrees; follow the project's linter config).
- One-line docstring: imperative mood, ends with a period — `"""Return the user's active sessions."""`
- Multi-line docstring: summary line, blank line, details (arguments, returns, raises).
- Type hints: `list[str]`, `dict[str, int]`, `X | None`; add `from __future__ import annotations` only when targeting Python < 3.10.
- Comments explain why, not what.

## Test-case matrix

| Case | Example |
| --- | --- |
| happy path | documented example input |
| boundary | empty list, zero, one element, max value |
| missing or optional | `None`, omitted keyword, empty file |
| invalid input | wrong type, out of range, malformed text |
| errors | expected exception type and message fragment |
| properties | order-independent, idempotent, inputs not mutated |

Write the tests before the implementation; they must fail on the stub and pass on the code.

## Skeleton

Start from `templates/function.py` and replace the `NotImplementedError` body.
