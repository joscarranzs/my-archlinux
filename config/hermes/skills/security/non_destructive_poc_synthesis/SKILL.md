---
name: non_destructive_poc_synthesis
description: Use when a finding must be proven without damage.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [PoC, Sandbox, Verification, AppSec]
    category: security
    requires_toolsets: [terminal, file]
---

# Non-destructive PoC synthesis

Converts a suspected vulnerability into a reproducible proof that touches nothing real: a unit
test that shows the injected statement reaching the sink, a local server, a container with fake
data. The rule is absolute — if the PoC can destroy data, exfiltrate, or hit production, it is
the wrong PoC.

## When to Use

- "demuéstralo", "confirma que es explotable", "esto es un falso positivo?"
- Before writing a finding in a report: unreproduced findings destroy trust.
- A scanner, a reviewer and the developer disagree about exploitability.
- Before and after a patch (`defensive_patch_and_regression_test` reuses it).

## Prerequisites

- A local copy of the target, its tests, and a sandbox: temp dir, `docker` with a throwaway
  network, or a local server bound to `127.0.0.1`.
- Explicit scope from the owner: what may be executed. No scope, no PoC.

## How to Run

```text
/non-destructive-poc-synthesis prove the path traversal without writing outside /tmp
```

## Quick Reference

| Finding | Benign proof |
|---|---|
| SQLi | payload that changes the returned row count, or `SELECT 1/0`-style error |
| Command injection | `echo $((1+1))` / `id` output in the response, never a destructive command |
| Path traversal | read `/etc/hostname` or a file you created in `/tmp`, never write/delete |
| SSRF | request `http://127.0.0.1:<your own listener>/` and show it hit |
| XSS | `alert`-equivalent in a headless browser against your own instance |
| Auth bypass | access an endpoint as the wrong user, read-only method |
| Race | two parallel reads/creates on throwaway ids |
| Deserialization | a payload that only prints, no gadget chain that executes commands |

## Procedure

1. **Write the scope first**: target instance (local), allowed verbs (read, create in a scratch
   tenant), prohibited ones (delete, update others, outbound to the internet). One paragraph.
2. **Build a failing test or a script** that expresses the payload, not a shell one-liner you
   will mistype. Tests are reusable, reviewable and repeatable.
3. **Use your own listener for outbound proofs**: `python3 -m http.server 8899` on localhost and
   show the request arriving — that proves SSRF without touching cloud metadata.
4. **Bound every side effect**: `--dry-run` where the app has one, a scratch database, a temp
   directory you created and can delete.
5. **Capture evidence as text**: the request (redacted), the response fragment that differs from
   the benign baseline, the log line, the file:line. Screenshots are secondary.
6. **Show the baseline**: same request with a benign value, then with the payload. The
   difference is the proof; a lone suspicious response is not.
7. **Run it twice** to rule out flakiness (especially races and cache effects).
8. **Store the PoC** in the report or a `pocs/` dir with a header stating scope and cleanup, and
   delete any artifact it created.

## Pitfalls

- **`DROP TABLE`, `rm -rf`, `curl` to a real external host** as "proof". That is an incident, not
  a PoC.
- **Running against staging shared with others** without permission; race conditions and
  destructive payloads do not know they were tests.
- **Real credentials in the script**; use a throwaway account and redact tokens in the output.
- **One-shot curl with no baseline**: unreviewable and unverifiable later.
- **A PoC that proves the tool, not the app** (e.g. showing that `eval` exists in the stdlib).
- **Leaving the harness behind** — a `pocs/` script that calls the production URL is a finding
  of its own.
- **Timeouts ignored**: a hanging request may be a DoS you just caused. Always set
  `--max-time`.

## Verification

```text
uv run --with pytest pytest -q pocs/test_traversal.py ; echo "exit=$?"
```

The test fails on the vulnerable revision with a message naming the payload and the observed
behaviour, passes on the patched one, and `git status` shows no artifact outside the repo's
scratch paths.
