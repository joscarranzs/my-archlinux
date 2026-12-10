---
name: defensive_patch_and_regression_test
description: Use when fixing a vulnerability and locking it down.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Remediation, Patch, Regression-Test, AppSec]
    category: security
    requires_toolsets: [terminal, file]
---

# Defensive patch and regression test

Fixes the vulnerability at the control point, in the project's own idiom, and leaves a test
that fails if the fix is reverted. The PoC from `non_destructive_poc_synthesis` becomes the
regression test; the patch stays small enough to review and backport.

## When to Use

- "arréglalo", "parchea esto y que no vuelva", "hay que subir el fix a producción"
- Immediately after a confirmed finding with a working PoC.
- A previous fix was bypassed because it patched the symptom or one call site.
- Preparing a security release with a backport to older branches.

## Prerequisites

- A confirmed finding: path, control that is missing, and a benign payload.
- The repo's conventions and gates (`idiomatic_code_generation`), test runner
  (`test_driven_verification`).

## How to Run

```text
/defensive-patch-and-regression-test patch the traversal and add the test that blocks it
```

## Quick Reference

| Vulnerability | Control to add |
|---|---|
| SQLi | parameter binding; identifier allowlist |
| Command injection | argv array, no shell; command allowlist |
| Path traversal | resolve + `is_relative_to(root)`, reject absolute |
| SSRF | scheme/host allowlist, resolve DNS, block private ranges |
| XSS | context-aware escaping, CSP, sanitizer allowlist |
| BOLA | authorization check on the loaded object, in the handler |
| Mass assignment | explicit input schema / allowlist per endpoint |
| Race | transaction + row lock or unique constraint + idempotency key |
| Unsafe deserialization | typed parser / SafeLoader; no `pickle` over input |
| Missing auth | middleware at the route group, then a test per route |

## Procedure

1. **Fix at the control point, not at the call site**: a sanitizer added to one handler leaves
   the other nine; put the control in the data access layer or the boundary validator.
2. **Keep the change minimal and reversible**: one concern per commit, conventional message
   naming the vulnerability class (`fix(auth): enforce ownership on invoice fetch`).
3. **Write the regression test from the PoC**: assert the payload is rejected or neutralised,
   and keep a positive case so a blanket deny does not pass as a fix.
4. **Prove the test catches the bug**: revert the fix, watch it fail, re-apply. A test that
   passes both ways is decoration.
5. **Check the siblings**: `search_files` for the same pattern and fix every occurrence, or
   document why the others are safe.
6. **Defence in depth where cheap**: validation at the boundary plus hardening at the sink.
   Do not rely on one layer for a critical class.
7. **Do not break the API**: if the fix changes responses (status code, field), document it and
   check the clients. A security fix that silently breaks consumers gets reverted.
8. **Backport deliberately**: cherry-pick the fix to maintained branches, and bump the version
   so operators can tell patched from unpatched.
9. **Verify**: full suite, the PoC as a test, and the scanner that reported it (if reachable)
   no longer flags it.

## Pitfalls

- **Sanitising on output only** when the data is also used in a query: fix every sink.
- **Blocklist filters** (`replace("../", "")`) bypassed with encoding or nesting; allowlists and
  structural checks hold.
- **A regression test that asserts the exception type** of an internal error, coupling the test
  to the broken behaviour.
- **Fixing the demo payload, not the class**: `' OR 1=1 --` blocked, `" OR 1=2 --` not.
- **Silent behaviour change** in a hotfix that nobody documents.
- **Patching without a version bump** so the vulnerable artifact stays indistinguishable.
- **Removing the feature** instead of fixing it, without telling the owner.

## Verification

```text
uv run --with pytest pytest -q <test_file> ; git stash && uv run --with pytest pytest -q <test_file> ; git stash pop
```

The test passes with the fix, fails without it, and the full suite is green with the same gates
(lint, types) the repo runs in CI.
