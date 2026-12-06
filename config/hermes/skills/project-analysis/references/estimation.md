# Estimation

An estimate is a **range with a basis and a confidence**, never a single number handed to
someone who will treat it as a promise.

## The Cone of Uncertainty

McConnell's formulation of Boehm's data: at the start of a project the estimate is wrong by
roughly **0.25x to 4x**; at initial concept the error is a factor of **2x to 4x**, and the
cone narrows mostly in the first **20–30%** of calendar time as unknowns resolve.

What that implies:

- A single number early is a lie with a deadline attached.
- Committing inside the wide part of the cone guarantees "late" before work starts. Commit
  to the next slice instead.
- Re-estimate at each narrowing (spike done, design chosen, first slice shipped) and say what
  changed.

## Methods, cheapest first

| Method | Use when | Cost | Accuracy |
| --- | --- | --- | --- |
| Order by cost of delay, no numbers | Triage | minutes | n/a |
| Relative size (S/M/L, points) | Many similar items, one team | low | do not convert to hours |
| Decompose and estimate parts | Known shape, one deliverable | medium | error compounds |
| Historical: last 10 similar changes | You have repo history | low | usually the best available |
| Reference-class forecasting | New domain, no history | needs a base | good on ranges, not on details |

Story points measure **relative effort**, not time. Converting them to hours reintroduces the
false precision they exist to avoid.

## Decomposition

- Estimate in pieces no larger than a day or two; big pieces hide the unknown.
- Estimate **the unknown separately** and mark it as such: "import path: 2–5 days, or 2 weeks
  if the provider's pagination is broken".
- Slice vertically so each piece is demonstrable; a piece you cannot show is not estimable.
- Include the unglamorous work explicitly: tests, migration, docs, review, deploy, rollback.
  It is usually 30–50% of a change and the first thing forgotten.

## Reporting

```
Feature X: 3–6 days (confident it is not 1; not confident it is under 8)
Basis: the last three similar features took 3, 4 and 9 days; the 9 had a schema change
Narrows when: the provider's export format is confirmed (spike, 0.5 day)
```

- Give the range, the basis, and the condition that would narrow it.
- Say what the estimate excludes: testing environment, approvals, waiting time.
- Never average optimistic and pessimistic into one number — that discards the information
  the range carries.

## Buffers

- Put uncertainty in the plan as a **visible reserve**, not as optimism spread across every
  task.
- A reserve of 15–25% on a known shape, more when the domain is new. Say it out loud; a
  hidden buffer is a hidden risk.
- Track consumption: a reserve spent in week one is information, not a formality.

## When the estimate is wrong

It will be. The honest sequence is: state the new range, name the driver (rework, scope,
unknown), say what it does to the date, and offer the choice (cut scope, move date, add
resource). Silently absorbing the overrun is how trust is spent without a decision.

## Checklist

- [ ] Estimates are ranges with a stated basis.
- [ ] The unknown is estimated separately and has a spike attached.
- [ ] Tests, migration, docs and deploy are included in the number.
- [ ] Story points were not converted to hours.
- [ ] Buffers are visible and tracked.
- [ ] A re-estimate happened at the last narrowing, and it was written down.
