---
name: automated_bug_reproduction
description: Use when writing a failing test that reproduces a bug.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Testing, Bugs, Reproducibility, Pytest]
    related_skills: [autonomous_root_cause_investigation, self_verified_bug_fixing]
---

# Automated Bug Reproduction

Turns a reported or investigated bug into a deterministic failing test that fails for the bug's own reason, in isolation from the rest of the system, before any production code changes. Assumes the failing path or root cause is identified (`autonomous_root_cause_investigation`); the fix itself is `self_verified_bug_fixing`.

## When to Use

- A bug report, stack trace or failing scenario needs a permanent guard test.
- You are about to fix a defect and need red-before-green proof.
- A flaky failure must be pinned down with a test that fails consistently first.

Don't use for: new-feature tests; tests that pass on current code (not a reproduction).

## Prerequisites

Know the project's test runner and layout (pytest, unittest, Jest, go test...): inspect manifests, `tests/` and CI with `search_files` and `read_file`, run via `terminal`. If pytest is not installed project-wide, run it through `uv run --with pytest pytest`. Follow the framework the repo already uses.

## How to Run

Write one failing test → run it alone → confirm it fails and the failure message is the bug → keep it red for the fix. Isolation recipes live in `references/reproduction-patterns.md`; the case record in `templates/reproduction-case.md`.

## Procedure

1. **State the bug in one sentence with input and expected behaviour.** For example "`parse_duration(\"1h30m\")` raises ValueError; expected 5400". That sentence becomes the test name and docstring.
2. **Pick the narrowest level that still shows the bug.** Unit test of the responsible function when the defect is there; integration test through API/CLI only when the failure appears crossing a boundary. No end-to-end harness for a pure-function bug.
3. **Build the input by hand from the report.** Exact payload, header, env var, file content or timing sequence. Use `tmp_path`/`tempfile` for files and `monkeypatch` for env vars and network calls; fixtures must undo themselves.
4. **Assert the observed wrong outcome, not the implementation.** `with pytest.raises(SpecificError):` or `assert result == expected`; if state is wrong, assert that state. Never `assert False` placeholders.
5. **Run only the new test.** `pytest tests/test_x.py::test_y -x -vv` (or the repo's runner). Confirm the failure is the bug's exception or assertion, not an import error, typo or missing fixture; fix the harness until it fails for the right reason.
6. **Prove isolation and determinism.** Run it three times: same failure every time, no network, no dependence on the clock (freeze or inject time), no ordering dependence (alone and with the file). If it passes alone but fails in suite, find the shared state first.
7. **Keep production code untouched.** The reproduction contains only test code and fixtures; the bug must still exist in the tree.
8. **Record the case** in `templates/reproduction-case.md`: command, observed failure, expected result after the fix, and why this test fails only because of the bug.

## Pitfalls

- A failure with `ImportError`, `NameError` or missing fixture is a broken harness, not a reproduction; the failure must be the reported symptom.
- Tests tied to real network, today's date or unseeded randomness are flaky; inject time and randomness, mock at the boundary.
- Asserting exact error prose can break on rewording; assert the type plus a stable fragment with `match=`.
- Don't patch the function under test; patch its dependencies only.
- If the test is green on buggy code, the input does not reach the bug or the harness is wrong; adjust until red.
- One reproduction test per bug; parametrize variants under it instead of growing a new suite.

## Verification

`pytest <path>::<test> -x -vv` (or the project's runner) fails on the current code with the bug's own exception or assertion, deterministically across three runs, with production files unchanged.
