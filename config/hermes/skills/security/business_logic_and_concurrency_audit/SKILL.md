---
name: business_logic_and_concurrency_audit
description: Use when the bug is in the rules, not the syntax.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [IDOR, BOLA, Race-Condition, Business-Logic]
    category: security
    requires_toolsets: [terminal, file]
---

# Business logic and concurrency audit

Finds the vulnerabilities no scanner sees: object-level authorization gaps, state machines that
can be skipped, quantities and prices that accept impossible values, and check-then-write races
that let a request win twice. It needs a working deployment or a test harness, not just reading.

## When to Use

- "se puede abusar de esto?", "cupones/saldos/reembolsos", "condiciones de carrera", "IDOR"
- Any endpoint that takes an object id, a quantity, an amount, or a state transition.
- Flows with money, quotas, invitations, approvals, or multi-step onboarding.
- After the auth audit: BOLA lives one layer below role checks.

## Prerequisites

- Two accounts in different tenants/roles (this is the whole method: A tries to touch B).
- A local instance or staging, never production data (`non_destructive_poc_synthesis`).
- `curl`/`httpx` for parallel requests; `ab`/`hey`/`xargs -P` for bursts.

## How to Run

```text
/business-logic-and-concurrency-audit can I apply the same coupon twice or use someone else's order id?
```

## Quick Reference

| Class | Test |
|---|---|
| IDOR / BOLA | As user A, request B's object id with A's token |
| Forced browsing | Call admin/step endpoints directly, skipping the UI |
| Price/quantity | Negative, zero, fractional, huge, integer overflow |
| State machine | Jump to the final step; replay the confirm call; cancel after ship |
| Double spend | Two parallel requests with the same balance/coupon/idempotency key |
| TOCTOU | Interleave check and write (`sleep` in a local patch, or burst traffic) |
| Mass assignment | Send `role`, `is_admin`, `balance` in the update body |
| Enumeration | Sequential ids in responses, 404 vs 403 differences |
| Rate limits | Per-account vs per-IP; header spoofing bypasses it |

## Procedure

1. **Model the state machine** from the code: states, allowed transitions, who may trigger each.
   Any transition reachable without its precondition is a finding.
2. **Test object authorization with two identities**, on every endpoint that takes an id
   (including nested: `/orgs/1/users/2`). Change only the id, keep A's credentials.
3. **Attack the numbers**: negative totals, quantity 0, `-1`, decimals where integers are
   expected, currency mismatch, percentage over 100, coupon stacking, rounding on refunds.
4. **Replay and parallelise**: send the same mutation twice, then 20 times concurrently
   (`seq 20 | xargs -P20 -I{} curl ...`). A double credit, double booking or double refund is
   a race, not a UI bug.
5. **Check atomicity of check-then-write**: read the code for `SELECT ... if ok: UPDATE` with no
   transaction, row lock (`SELECT ... FOR UPDATE`), unique constraint, or idempotency key.
6. **Mass assignment**: post extra fields and see if they stick (`role`, `verified`, `owner_id`).
   The fix is an explicit allowlist per endpoint, not a blacklist.
7. **Verify impact in business terms**: money moved, quota granted, someone else's data read.
   "The API returns 200" is not impact.
8. **Report each with the exact request pair** (A's token + B's id) and the state after, then
   hand the fix to `defensive_patch_and_regression_test`.

## Pitfalls

- **Testing with one account.** Every BOLA/IDOR class is invisible with a single identity.
- **Trusting 403 vs 404.** The difference itself leaks existence; note it.
- **Assuming a unique index exists** because the ORM declares `unique=True` — check the migration.
- **Confusing idempotency key support with idempotency**: the key must be stored and checked
  in the same transaction as the effect.
- **Rate limits per IP** on an API behind a proxy that forwards a spoofable header.
- **Testing races on a single-threaded dev server**: it serialises and the bug disappears.
  Use the real server, or patch in a sleep to widen the window.
- **Destroying data in the name of testing**; use throwaway accounts and reversible actions.

## Verification

```text
seq 20 | xargs -P20 -I{} curl -s -o /dev/null -w '%{http_code}\n' -X POST -H "Authorization: Bearer $TOKEN" -d '{"coupon":"X"}' http://localhost:8000/redeem | sort | uniq -c
```

One redemption succeeds and nineteen fail (or the total is credited once). The finding is
confirmed only when the state after the burst shows the effect the code was supposed to prevent.
