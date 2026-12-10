---
name: incremental_migration_strategy
description: Use when replacing a legacy path without a rewrite.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Migration, Strangler-Fig, Dual-Write, Legacy]
    category: engineering-leadership
    requires_toolsets: [file, terminal]
---

# Incremental migration strategy

Replaces a legacy path in phases that each leave the system working and reversible: strangler
fig at the edge, dual write with reconciliation for data, shadow reads for validation, expand
and contract for schemas. It does not design the new system (`system_decomposition`).

## When to Use

- "hay que migrar esto sin parar el servicio", "reescritura o strangler?", "cómo cortamos"
- A legacy module, database, vendor or API must be replaced while live.
- Someone proposes a rewrite that lands in one deploy.
- A schema change needs old and new code running at once.

## Prerequisites

- The current readers and writers of the thing being replaced — all of them, including reports,
  cron jobs, analytics and exports.
- A parity check you can run: counts, checksums, sampled diffs.

## How to Run

```text
/incremental-migration-strategy migrate the billing reads off the legacy DB
```

## Quick Reference

| Pattern | Use when | Cost |
|---|---|---|
| Strangler fig | Traffic can be routed per endpoint/tenant | routing layer + fallback |
| Shadow read | New path can run alongside and be compared | double read, no write risk |
| Dual write | Both stores must accept writes during transition | reconciliation job |
| Backfill in batches | Historical data must move | idempotent writer + progress |
| Expand/contract | Schema or contract change under old clients | two deploys minimum |
| Bulk export/import | The old system can be frozen briefly | downtime window |

## Procedure

1. **Map every reader and writer first.** A migration that misses one consumer is a second
   migration. Include cron, BI, exports, mobile clients, and anything holding a cached token.
2. **Pick the pattern by data ownership**, not by preference: routing → strangler; validation →
   shadow; unavoidable concurrent writes → dual write with reconciliation; schema → expand and
   contract.
3. **Define the end state and the decommission step** before phase one. "Both paths forever" is
   how the legacy system survives the migration.
4. **Write the phases with exit criteria that are commands**, not opinions: "parity diff < 0.01%
   over 24 h", "zero writes to the old table for 48 h", "all consumers on the new client".
5. **Make every phase reversible.** For each one, state the rollback (route back, stop dual
   write, restore snapshot) and whether it needs a deploy.
6. **Reconcile continuously, not at the end.** Dual write needs a job that compares both stores
   and reports drift with the specific rows; silent divergence is the failure mode.
7. **Shadow before switching reads**: run the new query/write against real traffic and compare
   results, without serving them.
8. **Cut over per cohort** (tenant, region, percentage) with a soak time, not all at once — and
   hold with a flag (`blast_radius_and_killswitch_design`).
9. **Contract last**: after no writer uses the old field/path, remove it in a separate deploy.
   Expand and contract are never one deploy.
10. **Delete the old code** and write the line in the changelog that says so. Migrations die of
    politeness, not of difficulty.

## Pitfalls

- **Big-bang cutover** justified by "the new one is better". It always is, in staging.
- **Dual write without reconciliation**, which is a fork disguised as a migration.
- **Renaming in place** (contract before expand): old clients break during the deploy window.
- **Forgetting the readers nobody owns**: analytics, exports, a cron job from 2019.
- **No parity definition**, so "looks fine" becomes the exit criterion.
- **Backfill that cannot resume** after a failure; make it idempotent and restartable.
- **Keeping both paths** because removal is scary. That decision has a cost; price it.
- **Migration measured in code written**, not in consumers moved.

## Verification

```text
<parity command> ; <consumer check, e.g. rg 'legacy_client' --files-with-matches | wc -l>
```

Each phase lists an exit criterion with a command and an expected output, a rollback that does
not depend on the phase succeeding, and a final step that deletes the old path.
