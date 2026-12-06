# Execution control

The job is to know, at any moment, **what was planned, what is done, what it cost**, and to
act on the difference. Everything else is reporting.

## WBS: the work breakdown

- Deliverable-oriented, not activity-oriented: "export endpoint + migration + test" rather
  than "work on export".
- Rule of thumb: decompose until a piece is **estimable in days and verifiable by a check**.
- Every piece has one accountable owner. Shared ownership is no ownership.
- The WBS is the baseline for scope: **if it is not in the WBS, it is not in the project** and
  becomes a change request.
- Keep a separate list of what was explicitly excluded; that list is what protects the date.

## Sequencing

- **Risk first**: the assumption most likely to be wrong goes first, while change is cheap.
- **Walking skeleton**: the thinnest end-to-end path touching every boundary (input, storage,
  output), deployed continuously. Integration risk surfaces early; features fill it in.
- **Critical path**: the longest chain of dependencies. Shortening it requires cutting scope
  or removing a dependency; adding people makes it longer (Brooks).
- Parallelise only independent work. Parallel work on one dependency multiplies coordination,
  not throughput.

## Earned value, the honest scoreboard

Three numbers in one unit (money, days or points):

| Term | Meaning |
| --- | --- |
| **PV** planned value | Budgeted cost of the work scheduled to be done by now |
| **EV** earned value | Budgeted value of work actually finished |
| **AC** actual cost | What was actually spent |
| **BAC** budget at completion | Total approved budget |

| Measure | Formula | Reads as |
| --- | --- | --- |
| Schedule variance | SV = EV − PV | Ahead (+) / behind (−) |
| Cost variance | CV = EV − AC | Under (+) / over (−) |
| Schedule index | SPI = EV ÷ PV | 1.0 = on pace |
| Cost index | CPI = EV ÷ AC | 1.0 = on budget; 0.8 = 80 cents of value per unit spent |
| Estimate at completion | EAC = BAC ÷ CPI | Projected final cost at current efficiency |
| To-complete index | TCPI = (BAC − EV) ÷ (BAC − AC) | Efficiency needed from here to hit budget |

Rules that keep it honest:

- Earn value only on **objectively verified** completion, never on self-reported percent.
  "90% for three weeks" is the classic symptom of a soft baseline.
- Read the **trend**: one period below 1.0 is a data point, three in a row is a pattern.
- A low CPI with a low SPI means resources are burning faster than results are produced — a
  different problem from "running late", and a different fix.
- For a solo project the same idea works in days: planned days vs finished days vs spent days.

## Ownership: RACI, minimal

For each significant piece or decision: **R**esponsible (does it), **A**ccountable (answers for
it, exactly one), **C**onsulted, **I**nformed. If two boxes hold A, the piece has no owner.

## Change control

One gate, one artefact:

```
Change: <what is being added or altered>
Reason: <why now>
Effect: scope +X | schedule +Y days | cost +Z | quality risk: <what degrades>
Decision: accepted / rejected / deferred, by <who>, on <date>
```

A change accepted without the three effects stated is scope creep wearing a ticket. Conversely,
refusing all change is how a project delivers something nobody needs: the gate makes the trade
visible, it does not forbid it.

## Status reporting

Weekly, one page, same shape every time (`templates/status-report.md`):

- **Done since last report**, verifiable (shipped, merged, measured).
- **Next**, with the date of the next demonstration.
- **Variances**: schedule, cost, and the named driver — in plain language, not just indices.
- **Risks**: new, escalated, closed.
- **Decisions needed**, each with a deadline and an owner.

Ends with a decision and an owner, or it is a newsletter.

## Closing

- Delivered vs baseline: scope, date, cost, and the deviations with their causes.
- What was **not** delivered, and where it went (backlog, debt, cancelled).
- Debts taken deliberately, each with the condition that repays it.
- Lessons into exactly one change for the next project — three wishes nobody implements is
  the same as none.

## Checklist

- [ ] WBS exists, deliverable-oriented, each piece with one owner and a check.
- [ ] The riskiest assumption was sequenced first.
- [ ] A walking skeleton is deployed and kept deployed.
- [ ] Baseline (scope, date, cost) is written; variances are computed, not guessed.
- [ ] Value is earned only on verified completion.
- [ ] Every change to scope/date/cost went through the gate with its effects stated.
- [ ] Status reports end with a decision and an owner.
- [ ] Closure names what was not delivered and which debts were taken.
