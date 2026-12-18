# Triage playbook

## Where the commands live

- Python: `pyproject.toml`, `pytest.ini`, `Makefile`, `tox.ini`, CI workflow yaml.
- JavaScript: `package.json` scripts, lockfile, CI workflow.
- Run the exact failing test node first (`pytest tests/test_x.py::test_y -x`), then the file, then the suite; keep the exit code.
- Shell/CLI: rerun with verbose flags and capture `$?`.

## Reading stack traces

- Last frame inside project code = crash site; earlier frames are context.
- Chained exceptions: `During handling of the above exception` is `__context__`; `The above exception was the direct cause` is `__cause__` (`raise X from Y`). Fix the cause, not the wrapper.
- `traceback.TracebackException.from_exception(exc, capture_locals=True).print()` shows locals per frame; `chain=False` hides chained exceptions.
- Native crash or segfault with no Python trace: `faulthandler` (enabled by default under pytest; `python -X faulthandler`), or `pytest -o faulthandler_timeout=10` to dump stacks of hanging tests.
- pytest options: `--tb=short|long|native|no`, `-x`, `--maxfail=N`, `-l` (show locals), `--lf` (last failed), `--pdb -x` (post-mortem on first failure), `--trace` (pdb at test start), `--pdb` alone (pdb on every failure).

## Log sources

| Source | How to read |
| --- | --- |
| systemd | `journalctl -u <unit> --since "10 min ago" -p warning` |
| Docker | `docker logs <container> --since 10m` |
| App log files | `search_files` for the timestamp or id, then `read_file` around the hit |
| CI | job page or `gh run view <id> --log-failed` |
| Web server | error log first, then access log; correlate by request id if present |

- Toggle the app's own logger level; never leave ad-hoc stdout prints.
- The logger format defines the timezone; check it before ordering events.

## Debugger recipes (Python)

```bash
python -m pdb script.py          # stops before first line: l, n, s, c, p x, w, q
python -m pdb -p <pid>           # attach to a running process (3.14+)
```

- Post-mortem after a crash in the REPL: `pdb.pm()`; `up`/`down` walk frames, `p name` inspects values.
- pytest: `pytest --pdb -x` drops to pdb on the first failure; `breakpoint()` inside code or tests works and pytest manages capture.
- `exceptions` in pdb (3.13+) lists and jumps between chained exceptions.
- In unattended runs, prefer non-interactive probes (assertion prints, `pytest -l --tb=long`) — pdb needs a TTY.

## Bisect recipes

```bash
git bisect start <bad> <good> --
git bisect run pytest tests/test_x.py::test_y -x
git bisect reset
```

- `git bisect run` exit codes: 0 good, 1 bad (test fails), 125 skip (build broken). Test the script on both ends first.
- `git log -S "<symbol>"` and `git log -G "<regex>"` find commits that added or removed a string; `git blame -L <start>,<end> <file>` shows the last change per line.
- Bisect checks out commits: commit or stash unrelated edits first; use `--first-parent` when merges are noise.

## Investigating without asking

Use the repo, logs and runtime you can access. Only a decision that truly needs the user (credentials, production data, ambiguous expected behaviour) becomes a one-line blocker report; everything else keeps moving.
