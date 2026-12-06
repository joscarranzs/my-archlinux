# Strategy

Strategy is the answer to "what do we test, at which level, and what evidence do we accept".
ISTQB's structure is the compact reference: **four test levels**, **four test types**, and a
risk-based choice of how much of each.

## The four levels

| Level | Objective | Basis | Typical owner |
| --- | --- | --- | --- |
| **Component** (unit) | Does this unit behave per its specification? | Detailed design / code | Developer |
| **Integration** | Do the parts work together: interfaces, contracts, data flow? | Interfaces, architecture | Developer |
| **System** | Does the whole system meet its requirements, functional and non-functional? | Requirements, quality scenarios | Tester / developer |
| **Acceptance** | Does it satisfy the user's needs, and is it ready to ship? | Business needs, acceptance criteria | User / customer |

Each level has its own objective. Testing the same thing at every level is cost without
confidence; the pyramid exists because higher levels cost more per defect found.

## The four types

- **Functional** — what it does: rules, workflows, calculations.
- **Non-functional** — how well: performance, security, usability, reliability, compatibility
  (the ISO/IEC 25010 characteristics are the checklist).
- **Structural / white-box** — coverage of the implementation: statements, branches, paths.
- **Change-related** — confirmation (the fix works) and regression (nothing else broke).

## Risk-based allocation

Score each area on consequence × likelihood, then allocate effort:

| Risk | Effort | Levels |
| --- | --- | --- |
| Loss of money, data or access | Deepest | Unit for rules + integration for contracts + one E2E journey |
| Wrong output, recoverable | Medium | Unit + a targeted integration test |
| Cosmetic, easily reverted | Minimal | Manual or none |

Write down what is deliberately untested and why. An unwritten gap is discovered in production
with a surprised face.

## Test conditions and cases

- A **test condition** is what must be verified ("admin cannot read another tenant's invoice").
- A **test case** is how: preconditions, input, steps, expected result.
- Derive conditions from every source of truth: requirement, acceptance criterion, architecture
  quality scenario, known bug, risk.
- Keep cases traceable with a string, not a tool: the requirement id in the test name.

## Exit criteria

Write before running:

- [ ] All planned cases executed, or explicitly waived with a reason.
- [ ] Blocking defects closed; known defects listed with severity and an accepted risk.
- [ ] Acceptance criteria of the release scope verified by test or recorded command.
- [ ] Regression suite green on the artefact that will ship (not on a branch).
- [ ] Non-functional checks that were promised have results, not intentions.

Without exit criteria, "tested" is an opinion and release decisions become political.

## Test plan, minimum

For anything non-trivial: scope and out-of-scope, levels and types used, environments, data,
schedule, roles, entry/exit criteria, and the risk list. One page. ISO/IEC/IEEE 29119-3 defines
the full documentation set; use it as a menu, not a mandate.

## When there is no time

Rank by blast radius and test only that, then say what was skipped:

1. The path that moves money or deletes data.
2. The path that authenticates or authorises.
3. The path that runs on every request (so a bug multiplies).
4. The one journey the product exists for, end to end.

Everything else is an accepted risk, written down with the date.

## Checklist

- [ ] Levels chosen, and each has an objective written down.
- [ ] Types covered: functional, the promised non-functionals, regression.
- [ ] Effort follows consequence × likelihood.
- [ ] Untested areas named, with the reason.
- [ ] Exit criteria written before the run.
- [ ] The artefact tested is the artefact that ships.
