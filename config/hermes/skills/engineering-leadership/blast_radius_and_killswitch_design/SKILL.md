---
name: blast_radius_and_killswitch_design
description: Use when a change could fail loudly in production.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Risk, Feature-Flags, Rollback, Production]
    category: engineering-leadership
    requires_toolsets: [file, terminal]
---

# Blast radius and killswitch design

Defines, before the change ships, what breaks if it fails, who notices, how it is stopped in
minutes, and which objective number triggers the stop. It does not write the feature and does
not review its code.

## When to Use

- "qué pasa si esto falla en prod", "necesitamos un flag?", "criterios de rollback"
- Anything on the write path of money, auth, data or notifications.
- A migration, a new dependency, a new scheduled job, a change to a shared service.
- Before a launch, or after an incident that had no stop button.

## Prerequisites

- The change, its consumers, and who owns the affected service.
- The flag system that exists (or the decision to add one) and the deploy/rollback story.

## How to Run

```text
/blast-radius-and-killswitch-design define containment for the new pricing write path
```

## Quick Reference

| Field | Must answer |
|---|---|
| Failure unit | One request, one tenant, one region, the whole write path? |
| Who notices | Which alert, which dashboard, which customer |
| Detection lag | Seconds, minutes, or when finance reconciles |
| Kill switch | Flag name, default off, owner, how to flip and how long it takes |
| Rollback trigger | A number and a window (`error rate > 2% for 5 min`) |
| Rollback action | Revert deploy, flip flag, restore snapshot — and how long |
| Data | Can it corrupt or duplicate? Is there a reverse migration? |
| Canary | Percentage or tenant, duration, promotion criterion |

## Procedure

1. **Name the unit of failure** first. "Everything" is not a blast radius; "writes for tenants
   in EU, on the invoice table, for the 3 largest accounts" is.
2. **Enumerate failure modes**, including the boring ones: slow dependency, partial write,
   duplicate message, quota exhausted, clock skew, deploy during peak.
3. **Design the switch before the feature**: server-side flag, default off, evaluated in one
   place, with an owner and an expiry date. A flag nobody owns is permanent.
4. **Make the flip a runtime action**, not a deploy. If stopping the feature needs a 20-minute
   pipeline, it is not a kill switch — it is a hope.
5. **Write numeric rollback criteria with a window** and the person who decides. "If p95 >
   800 ms for 5 minutes after ramp, on-call flips the flag, no discussion." Ambiguity at 3am
   costs the most.
6. **Stage the exposure**: shadow/dry-run, then 1% or one internal tenant, then 10%, then the
   rest, each with an exit criterion and a minimum soak time.
7. **Handle data separately.** A flag does not undo a backfill: for schema or data changes,
   define the reverse path, the point of no return, and the restore test.
8. **Rehearse the kill switch** once in staging and time it. An untested switch is a
   hypothesis; write the measured time into the plan.
9. **Write it as a table** and attach it to the change (PR description or ADR). One page, no
   prose.

## Pitfalls

- **A flag with no owner and no expiry** becomes configuration debt that nobody dares remove.
- **Untested kill switch**, or one that only the author knows how to flip.
- **Rollback that requires a migration** — for data changes, plan the reverse before the
  forward.
- **Blast radius measured as "% of traffic"**, which hides that 40% of revenue is one tenant.
- **Detection as "we will watch the dashboard"**: no alert, no threshold, no one watching.
- **Canary without a promotion criterion**, so it stays at 1% for a month and then ships.
- **Flags evaluated on the client**, where an attacker or a cache decides the behaviour.
- **Silent degradations** (feature off) that look like an outage to the user and are not
  logged as one.

## Verification

```text
search_files '<flag_name>' <repo>   # server-side evaluation, default off
```

Each row of the table is filled with a number, a name, or a command; the flag exists in code,
defaults to off, has an owner, and the measured flip time is written down.
