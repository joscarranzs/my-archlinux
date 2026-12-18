# Reproduction patterns

## Choose the level

| Defect location | Test level | Tooling |
| --- | --- | --- |
| pure function or class in one module | unit test | direct import, `pytest.raises` |
| HTTP handler or CLI boundary | integration across the interface | test client, `CliRunner`, subprocess |
| file system, config or env vars | unit test with temp dirs | `tmp_path`, `monkeypatch.setenv`, `monkeypatch.chdir` |
| time, ordering or race | unit test with injected clock | inject a clock callable or project's time-freezing tool |
| browser or UI | end-to-end with the existing runner | Playwright/Cypress only if already present |

## pytest isolation tools

- `tmp_path` fixture: unique directory per test; `tmp_path_factory` for session scope.
- `monkeypatch.setattr(obj, "name", fake)`, `setenv`, `delenv`, `setitem`, `chdir`, `syspath_prepend`; all reverted at test end automatically.
- Block real HTTP globally in a test `conftest.py`: `monkeypatch.delattr("requests.sessions.Session.request")` in an autouse fixture.
- Yield fixtures for setup/teardown; side effects stay local to the test.
- Avoid patching builtins (`open`, `compile`); patch the module your code imports instead.
- `pytest.mark.parametrize` for variants; ids name each case.
- `pytest.raises(Error, match="stable fragment")` asserts type plus message.
- Flags: `-x -vv -k`, `--lf` (last failed), `--tb=short`, `-q`.

## Naming and place

- File follows the repo layout (`tests/test_<module>.py`); test name `test_<description>` states the wrong behaviour, e.g. `test_parse_duration_rejects_seconds_suffix`.
- One test asserts one bug; link the issue in a docstring if the repo does that.
- No production imports added just for tests; if a seam is missing, note it for the fix.

## Determinism checklist

- No real network, no `sleep` for races, no dependence on today's date or user home.
- Random values seeded or injected; tests do not assume order.
- Passes/fails identically alone (`pytest path::name`) and inside the whole file.
- Fails for the same reason three runs in a row; the message names the bug.

## When it will not reproduce

- Simplify the input until the failure disappears at a boundary; that boundary is the missing condition.
- Check environment differences: versions, env vars, locale, path separators.
- Use the investigation notes to trace the call path; if the report lacks inputs, record the gap instead of writing a speculative test.
