# Verification checklist

## Order of checks

1. Targeted reproduction test: `<runner> <path>::<test> -x -vv` — passes with no edits to the test.
2. Module tests: `<runner> tests/test_<module>.py`.
3. Full suite: `<runner>` (pytest, unittest, jest, `go test ./...`).
4. Static gates from CI/manifests: type checker (`mypy`, `pyright`, `tsc --noEmit`), linter (`ruff check`, `eslint`), build (`python -m build`, `npm run build`).
5. Review `git diff` for unintended files, debug prints, or formatting noise.

## Interpreting new failures

| Failure | Likely meaning | Action |
| --- | --- | --- |
| previously passing test now fails | regression from the patch | fix or narrow the patch; never edit the old test to hide it |
| test fails only alongside others | shared state or ordering exposed by the fix | isolate the fixture, rerun the full suite |
| type or lint error in a touched file | signature or typing incomplete | complete the fix, no suppressions |
| build fails | import or packaging issue | fix exports or import paths, rerun |
| suite was already red | pre-existing | record both failure lists, report honestly |

## Blast-radius review

- `search_files` the changed symbol: every call site checked.
- Public contract: return types, raised exceptions, serialized shapes, CLI output, file formats.
- Boundary behaviour: empty input, None/missing, wrong types, limits, unicode.
- Concurrency or ordering: if the code runs in threads, tasks or loops, repeat the related tests a few times.
- Data at rest: existing records, migrations, cached files still readable.

## Commit hygiene

- One commit for the fix and its test: `fix(scope): summary`, body states the cause and the proof; `Closes #N` when tracked.
- Keep the reproduction test; never commit debug output, skipped tests or disabled checks.
- If the patch grew past a few hunks, revert and split the refactor out first.

## Reporting

State: cause, patch location, tests added, commands run with results (pass counts, exit codes), pre-existing failures if any, and what was not run with the reason.
