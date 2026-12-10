---
name: test_driven_verification
description: Use when proving a change with tests that can fail.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Testing, TDD, Mocking, Verification]
    category: software-development
    requires_toolsets: [terminal, file]
---

# Test-driven verification

Writes the failing test first, then the code that makes it pass, and proves it with real
test output. Covers unit, integration and the seams where fakes belong. It does not chase
coverage percentages and does not mock what it can run.

## When to Use

- "añade tests", "esto está roto, demuéstralo", "no me fío del cambio"
- Before fixing a bug: a failing test that reproduces it is the only proof of the fix.
- A behavior has no test and lives in the critical path (auth, money, data loss).
- A test passed for the wrong reason (assert on a mock, no assertion, skipped).

## Prerequisites

- Runner discovery: `git ls-files | rg '(pytest.ini|tox.ini|conftest.py|vitest.config|jest.config|.mocharc|Makefile)'`
- `pytest` is not on PATH here: `uv run --with pytest pytest -q` or the repo's own
  `just test` / `pnpm test`. Stdlib fallback: `python3 -m unittest`.

## How to Run

```text
/test-driven-verification write the failing test for the retry cap, then fix it
```

## Quick Reference

| Goal | Command |
|---|---|
| One test | `uv run --with pytest pytest -q path/to/test_x.py::test_name` |
| Whole suite | `uv run --with pytest pytest -q` / `pnpm exec vitest run` |
| Watch a failure | add `-x -vv --tb=long` |
| Show output | `-s` (pytest) / `--reporter=verbose` (vitest) |
| Coverage | `uv run --with pytest --with pytest-cov pytest --cov=<pkg>` |
| Stdlib only | `python3 -m unittest -v tests.test_x` |

## Procedure

1. **Name the behavior** in the test name: `test_retry_stops_after_three_attempts`.
   Not `test_worker_2`.
2. **Write it failing first.** Run it and paste the failure in the report. A test that has
   never been red proves nothing.
3. **Assert on observable behavior** — return values, raised errors, rows written, requests
   made with their payloads. Not on internal call order unless the order is the contract.
4. **Fake only the boundary the test cannot own**: clock, network, payment provider,
   filesystem root. Use the seam `system_decomposition` named. Never mock the thing under
   test.
5. **Cover the failure paths that matter**: invalid input, exception from the dependency,
   timeout, empty result, duplicate submission. Happy path alone is a demo, not a test.
6. **Keep them deterministic**: no `sleep`, no real clock, no network, no shared temp paths,
   no dependence on test execution order. `tmp_path` / `t.TempDir()` for files.
7. **Run the whole suite**, not just the new file; the gate is the suite. Then run it twice
   to catch order dependence.
8. **Report**: test name, the red output, the green output, and what is still untested.

## Pitfalls

- **Assertions on mocks** (`assert_called_once`) instead of on behavior: they pass even when
  the code is wrong in the way that matters.
- **A test that cannot fail** — no assertion, `assert True`, or catching the exception it
  was meant to trigger.
- **Mocking the unit under test**, which turns the test into a change detector.
- **Flaky by construction**: sleeps, wall clock, ports, network, ordering. Fix the design
  (inject the clock) instead of adding retries to the test.
- **`skip`/`xfail` added to make the suite green.** That is a silent regression; report it.
- **Integration tests written as unit tests** because the unit test was easier — the seam is
  then untested at the layer that fails in production.
- **A pipeline reports the exit status of its last command.** `pytest | tail` exits 0 while
  the suite is red, so a "green" run may be tail's status. Use `set -o pipefail` or run the
  suite without the pipe before trusting `$?`.

## Verification

```text
uv run --with pytest pytest -q ; echo "exit=$?"
```

The new test fails before the change (shown in the report) and the full suite exits 0 after
it, twice in a row, from a clean checkout.
