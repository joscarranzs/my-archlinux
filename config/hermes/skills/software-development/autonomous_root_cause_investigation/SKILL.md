---
name: autonomous_root_cause_investigation
description: Use when diagnosing a failure from logs and stack traces.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Debugging, Logs, Root Cause, Git]
    related_skills: [automated_bug_reproduction, self_verified_bug_fixing]
---

# Autonomous Root Cause Investigation

Takes a failing command, test, crash or log report and traces it to the defect that causes it, acting on the repo and tooling without asking the user to run things or paste more data. Stops at a written root cause with evidence; turning it into a failing test is `automated_bug_reproduction`, the patch is `self_verified_bug_fixing`.

## When to Use

- The user reports an error message, stack trace, failing test, crash or misbehaviour in the repo.
- Logs or CI output need reading and correlating to find where the fault enters.
- "It worked before" or a regression needs the introducing change.

Don't use for: feature requests with no failure; bugs already reproduced and attributed (go to fixing).

## Prerequisites

Repo checked out, test/build commands discovered from the manifest, README, CI config or Makefile via `search_files` and `read_file`. Run commands through `terminal`; read code with `read_file`. Don't ask the user for output you can produce yourself.

## How to Run

Capture the failure → read the whole trace and relevant logs → locate the failing frame and its inputs → narrow with probes or bisect → state the cause. Triage recipes live in `references/triage-playbook.md`; record the chain in `templates/investigation-notes.md`.

## Procedure

1. **Reproduce the failure yourself.** Find the exact command in CI config, README, Makefile or test runner and run it. If it cannot run locally, capture the closest deterministic invocation (same input, same env vars) and note the difference. Never investigate from a partial message alone.
2. **Read the trace from the last frame backwards.** The last frame in *your* code (not library/stdlib) is the crash site; its caller and the values reaching it are the suspects. Chained exceptions matter: `__cause__` (`raise ... from ...`) is the original fault, `__context__` the incidental one. Keep locals with `traceback.TracebackException.from_exception(exc, capture_locals=True)` or `pdb.pm()`.
3. **Pull the logs around the timestamp.** App log files, `journalctl -u <unit>` for systemd services, CI job output; filter by request id, trace id or timestamp instead of reading megabytes. Read error level first, then the warnings just before it.
4. **Map the code path.** Use `search_files` for the error text, exception type and symbol; `read_file` the definition and every call site. Write the chain input → transform → failing line; the line where the invariant first breaks is earlier than the line that throws.
5. **Narrow the trigger.** Vary one input or condition at a time (smallest failing case); probe with `python -m pdb`, `breakpoint()` or temporary log level rather than scattering prints; check recent diffs with `git log -p -- <path>` and `git blame`.
6. **Find the introducing change on regressions.** `git bisect start <bad> <good>` then `git bisect run <failing command>` (exit 0 good, 1 bad, 125 skip unbuildable); `git bisect reset` at the end even on failure. Confirm the script passes on good and fails on bad before trusting the bisect.
7. **Separate root cause from symptom.** Stop only when you can answer what change or input, at which line, violates which invariant, to produce the observed effect. If the proposed fix is a catch or a retry, keep digging.
8. **Write the finding before changing code.** Record symptom, failing command, trace excerpt, root-cause line, trigger, evidence and confidence in `templates/investigation-notes.md`; state what remains unverified.

## Pitfalls

- A wrapped exception points at the re-raise, not the fault; inspect `__cause__`/`__context__` before blaming that line.
- Environment drift (wrong interpreter version, missing module, cwd, env var) mimics code bugs; check versions and env first.
- One log line without neighbouring timestamps is not evidence; correlate across processes and clocks (UTC vs local is a classic red herring).
- Never ask the user to paste what you can produce; if credentials or production access block reproduction, name the exact blocker in one line and finish the rest.
- A `git bisect run` script that exits 0 for both outcomes makes bisect lie; verify both ends first.
- Remove debug probes, `breakpoint()` calls and changed log levels before finishing.

## Verification

The written root cause names file, line, violated invariant and trigger; the failing command reproduces the symptom on demand; and the cause explains every symptom in the trace or logs without guesswork.
