---
name: system_decomposition
description: Use when a big change needs modules and contracts first.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Architecture, Modules, Contracts, Design]
    category: software-development
    requires_toolsets: [file, terminal]
---

# System decomposition

Splits a change into modules with explicit boundaries, contracts and data ownership before
any code exists. It does not choose technologies (`tradeoff_analysis`), estimate effort, or
produce a diagram nobody reads: the output is a contract table plus an ordered change list.

## When to Use

- "divide esto en módulos", "cómo estructuro X", "esto se me está yendo de las manos"
- More than three files or two concerns in one ticket.
- A module is being imported by everything, or two modules import each other.
- Before writing the first test of a feature that spans storage, domain and transport.

## Prerequisites

- The acceptance criteria from `requirement_refinement`; without them you are splitting fog.
- An import map: `python3 <skill_dir>/../codebase_exploration/scripts/repo_map.py <repo>`.

## How to Run

```text
/system-decomposition split the invoice import into modules with contracts
```

## Quick Reference

| Decision | Rule |
|---|---|
| Who owns data | The module that writes it, and only that module |
| Dependency direction | transport → application → domain; never back |
| Cycles | Extract the shared piece or invert with a callback; never merge "temporarily" |
| Contract | inputs, outputs, errors, side effects, forbidden actions |
| Fan-out | >7 modules for one feature means it is not one feature |
| Seams | clock, transport, repository injected at the boundary |

## Procedure

1. **List the verbs** the system must perform, derived from the acceptance criteria. Verbs,
   not nouns; nouns come from the data.
2. **Cluster verbs by data ownership.** Whoever writes the table/object owns the module that
   changes it. Two writers is a bug in the design.
3. **Draw the dependency direction** and check it is acyclic, in the direction
   transport → application → domain → nothing. A domain module that imports a web
   framework is a boundary leak, not a style issue.
4. **Write one contract block per module**:
   ```text
   module: importer
   in:      path (str, exists, <=50 MB), dry_run (bool)
   out:     Report{rows, skipped, errors}
   errors:  ParseError(row), PermissionError, QuotaExceeded
   effects: writes invoices table, one row per valid line
   never:   network calls, clock reads, logging secrets
   ```
5. **Name the test seams** — where a fake replaces the real world: repository, clock,
   HTTP client, filesystem root. If a seam does not exist, add a parameter now; it is
   cheaper than adding it under test pressure later.
6. **Produce the ordered change list**: file → module → new/edited → why. Dependency order,
   so every step leaves the repo runnable.
7. **Check the reverse direction**: can each module be deleted without touching the others?
   If not, the boundary is cosmetic.
8. **Hand off**: `idiomatic_code_generation` to write it, `test_driven_verification` for the
   seams.

## Pitfalls

- **Decomposing by layer only** (controllers/services/models) gives anemic modules that all
  change together. Decompose by what owns the data.
- **`utils` and `common` graveyards.** A shared module that needs no domain knowledge is a
  library; anything else is a missing boundary.
- **Abstractions with one implementation and no test seam.** Keep the concrete class; add
  the interface when the second caller appears.
- **Hidden global state** (module-level clients, caches, singletons) defeats every contract
  you write. Name it and pass it in.
- **Cross-module transactions.** If two modules must commit together, your ownership split
  is wrong — usually one module should own both writes.
- **Contracts with no errors.** A module that cannot fail is a module whose failure modes
  are undocumented.

## Verification

```text
python3 <skill_dir>/../codebase_exploration/scripts/repo_map.py <repo> --imports | grep -A20 <package>
```

No import cycle in the graph you produced, and every acceptance criterion maps to exactly
one module in the change list. If a criterion needs two modules, the split is incomplete.
