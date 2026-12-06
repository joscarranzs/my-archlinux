# Planning, estimation and economics

SWEBOK v4 KA9 (Management) and KA15 (Economics). Planning is deciding what to do next under
uncertainty; estimation is putting a range on it; economics is remembering that engineering
time is the cost and delay is a cost too.

## The Cone of Uncertainty

Steve McConnell's formulation of Barry Boehm's observation: at the start of a project the
estimate is wrong by roughly **0.25x to 4x**; at initial concept or product definition the
error is a factor of **2x to 4x**, and the cone narrows mostly during the first **20-30%** of
the calendar time, as unknowns get resolved.

Consequences:

- A single number early is a lie with a deadline attached. Give a range and the condition
  that would narrow it ("0.5-2 weeks; halves once the provider's API limits are known").
- **Committing inside the wide part of the cone** is how projects become late before they
  start. Commit to the next slice, not to the whole.
- Re-estimate when the cone narrows (spike done, design chosen, first slice shipped) and say
  what changed.

## Sizing methods, cheapest first

| Method | Use when | Cost |
| --- | --- | --- |
| Order by cost of delay, no numbers | Backlog triage | Minutes |
| Relative size (S/M/L, story points) | Many similar items, one team | Low; do not convert to hours |
| Decompose and estimate parts | A known shape, one deliverable | Medium; error adds up |
| Historical data (last 10 similar changes) | You have a repo with history | Low and the most accurate |
| Reference-class forecasting | New domain, no history | Requires a comparison base |

Story points measure **relative effort**, not time; converting them to hours reintroduces
the false precision they exist to avoid. If a number must be given to someone outside, give
a range plus the date it was estimated.

## Slicing

- Cut **vertically** (one behaviour, end to end) rather than horizontally (layer by layer).
  A slice that cannot be demonstrated is not a slice.
- First slice: the thinnest path that touches every boundary (input, storage, output) even
  if it does one trivial thing. It surfaces the integration risk while it is still cheap.
- Risk-first ordering: the part most likely to be impossible goes first, because finding out
  late is the expensive version.
- Keep a "walking skeleton" deployed continuously; features fill it in.

## Planning under uncertainty

- **Rolling plans**: detailed for the next 1-2 cycles, coarse beyond. Detail decays.
- **Buffers are explicit**: put the uncertainty in the schedule as a visible reserve, never
  as optimism spread across every task.
- **WIP limit** (Kanban): finish before starting. Parallel work multiplies lead time and
  hides the bottleneck.
- **Little's law** in practice: lead time = work in progress / throughput. If delivery is
  slow, cut WIP before adding people.
- **Brooks's law**: adding people to a late project makes it later — coordination cost grows
  faster than capacity. Especially true for a solo project that suddenly gets help.

## Economics

- **Cost of delay** is a first-class number: what each week without the feature costs in
  money, risk or blocked work. It reorders backlogs better than effort does.
- **Total cost of ownership** includes running it: hosting, maintenance, on-call attention,
  dependency updates. A cheap build with an expensive operation is expensive.
- **Options have value**: a reversible decision is worth paying a little for, because it
  buys information. The last responsible moment is a financial idea before it is an
  engineering one.
- **Sunk cost is not a reason**: code written is spent whether or not it ships. Decide on
  the future value, not the past effort.
- **Automate the repeated cost**: anything done weekly by hand at ten minutes is ~9 hours a
  year; that is the budget for a script, and usually the script wins.

## Tracking without theatre

Track **outcomes** (shipped, working, measured) rather than activity (hours, story points
burned). A burn-down that looks healthy while nothing is deployable is a comfortable lie.
Useful signals: cycle time per item, deploy frequency, escaped defects, and the ratio of
planned to unplanned work (if unplanned work dominates, the plan is fiction — fix the
reliability first).

## Checklist

- [ ] Is every estimate a range with a stated basis?
- [ ] Is the next slice small enough to finish and verify this cycle?
- [ ] Did the riskiest assumption get tested first?
- [ ] Is WIP limited, and is the bottleneck named?
- [ ] Is the cost of delay explicit where priorities conflict?
- [ ] Are buffers visible instead of hidden in optimism?
- [ ] Is tracking measuring delivery, not busyness?
