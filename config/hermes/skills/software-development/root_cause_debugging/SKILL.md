---
name: root_cause_debugging
description: Use when a failure needs a cause, not a patch.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Debugging, Root-Cause, Logs, Bisect]
    category: software-development
    requires_toolsets: [terminal, file]
---

# Root cause debugging

Finds why something fails before changing anything: reproduce, read the whole trace, form
falsifiable hypotheses, bisect the space, fix the cause. It does not guess-patch, add
retries, or silence the error to make it go away.

## When to Use

- "arregla este error" with a stack trace, a log line, or a failing build
- A bug reproduces sometimes or only in one environment.
- A previous fix did not hold, or the same symptom returned.
- A test is green but production behavior is wrong.

## Prerequisites

- The exact failing command, the input that triggers it, and the environment (branch, venv,
  versions). Without reproduction you are reading tea leaves.
- `search_files` to find the raise site; `git-workflow` if the cause is a regression.

## How to Run

```text
/root-cause-debugging the webhook worker drops events under load, find the cause
```

## Quick Reference

| Signal | Look at |
|---|---|
| Trace | Read top-to-bottom, then the innermost frame that is *your* code |
| Logs | `journalctl --user -u <unit> -n 200 --no-pager` / the app's log file |
| Recent change | `git log --oneline -20 -- <path>`, `git blame -L a,b <file>` |
| Which commit | `git bisect start`, `git bisect good <sha>`, `git bisect bad <sha>` |
| Intermittent | run N=50 times and count, then look at what varies |
| Resource | `ss -ltnp`, `df -h`, `free -m`, `ps -eo pid,rss,etime,cmd --sort=-rss \| head` |
| Env difference | `env \| sort`, `python3 -V`, pinned vs installed versions |

## Procedure

1. **Reproduce it yourself.** Copy the exact command and input. If it does not reproduce,
   the bug is environmental — say so and collect the difference, do not "fix" blind.
2. **Read the whole stack trace**, including the `Caused by` chain and the frames below the
   ones the user pasted. The interesting frame is usually the deepest one in your code.
3. **State one hypothesis, as a prediction**: "the worker re-reads the file after the queue
   drops it, so the count drops by exactly one per batch". A hypothesis that cannot be
   falsified is a story.
4. **Test the hypothesis cheaply**: one print/log, one assertion, one targeted run. Then
   remove the instrumentation.
5. **Narrow with data, not intuition**: `git bisect` for regressions, count by variant for
   intermittents, `-vv` logging for state, `strace`-level tools only when the syscall is
   the suspect.
6. **Write the failing test** that reproduces the cause (`test_driven_verification`), fix,
   and confirm the test flips to green.
7. **Look for the sibling bug**: the same mistake is usually in 2–3 call sites. `search_files`
   for the pattern and report what else is affected.
8. **Report**: cause (one sentence), evidence (log line, bisect result, test), the fix, and
   the blast radius you checked.

## Pitfalls

- **Fixing the symptom.** A retry, a `try/except: pass`, or an added `sleep` moves the
  failure; it does not remove it. If the cause is unknown, say so.
- **Trusting the error message's location.** Errors surface where they are detected, not
  where they originate (`KeyError` from a default, `None` from an optional call).
- **Chasing the first red herring**: the earliest warning in the log is often unrelated to
  the failure.
- **Changing several things at once**, which guarantees you cannot attribute the result.
- **Not checking the deployed version.** The running binary/container may be older than the
  checkout; `docker ps` image id, process start time, git sha in the build.
- **Instrumentation left behind.** Debug prints and lowered log levels ship into the diff.

## Verification

```text
uv run --with pytest pytest -q path::test_that_reproduces_the_bug && git diff --stat
```

The reproduction test was red before the fix and is green after, the full suite passes, and
the diff contains only the cause fix plus its test — no leftover logging or retries.
