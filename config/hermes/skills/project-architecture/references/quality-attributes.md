# Quality attributes

The architecture exists to satisfy qualities, so the qualities have to be written as
testable statements. The SEI's ATAM gives the mechanism: turn vague "-ilities" into
**scenarios** with a stimulus, a condition and a measurable response, prioritise them, and
check which structural choices actually serve them.

## The scenario format

Six parts, and a scenario missing any of them is a slogan:

| Part | Example |
| --- | --- |
| Source | A user, an operator, an external system |
| Stimulus | Requests a report during peak load |
| Environment | Normal operation, 50 rps |
| Artifact | The reporting endpoint |
| Response | Returns the first page in under 300 ms |
| Response measure | p99 < 300 ms, error rate < 0.1% |

Three useful kinds, per ATAM: **use case** scenarios (how it is used), **growth** scenarios
(anticipated changes: new provider, 10x data), **exploratory** scenarios (extreme stress that
exposes hidden assumptions). At least one growth scenario belongs in every blueprint — it is
what justifies modularity.

## The utility tree

A one-page prioritisation device: root = utility; children = the qualities that matter
(performance, availability, security, modifiability, usability, safety, cost); leaves =
concrete scenarios. Score each leaf twice: **importance** (to the business) and **difficulty**
(perceived risk of achieving it), as H/M/L. The high-importance/high-difficulty leaves are
where the architecture must be defended; the rest can be ordinary.

```
Utility
├─ Performance        p99 read < 200 ms at 50 rps            (H, M)
│  └─ Bulk import 100k rows < 5 min                          (M, H)
├─ Availability       99.9% monthly, degraded mode on DB loss (H, H)
├─ Modifiability      New payment provider in one module     (H, L)
└─ Security           No cross-tenant read via id swap        (H, H)
```

## Evaluating the design against them

The lightweight version of ATAM, doable in an afternoon:

1. State the business drivers in one line each.
2. Present the architecture in fifteen minutes.
3. List the architectural approaches taken (not patterns: the actual choices).
4. Build the utility tree with the scenarios above.
5. For each high-priority scenario, ask: **which decision makes this achievable, and what
   would break it?**
6. Record **risks** (a decision that threatens a scenario), **sensitivity points** (one
   decision where a small change swings a quality a lot), **tradeoff points** (one decision
   that helps one quality and hurts another).
7. Turn the risks into backlog items with owners.

Output is not a score — it is a list of risks and tradeoffs, which is exactly what a
blueprint needs to say out loud.

## Tradeoffs you will actually face

| Tension | Typical resolution |
| --- | --- |
| Performance vs modifiability | Keep the hot path simple and local; isolate the flexible parts behind a boundary that is not on the hot path |
| Availability vs consistency | Decide per operation: which is worse, a stale read or a failed write? |
| Security vs usability | Move the friction to setup, keep the daily path short |
| Cost vs reliability | Set an explicit target (SLO) instead of maximising; each extra nine costs more than it returns |
| Time to market vs quality | Take the debt consciously, write the repayment condition, keep it small |

Name the tension explicitly in the document. An architecture that claims to optimise
everything has not decided anything.

## Verification

- A quality scenario is satisfied only when something measurable proves it: a load test, a
  fault-injection test, a timing assertion in CI, a restore drill.
- A quality claim with no test is a hypothesis; label it as one and add the test to the
  backlog.
- Re-run the evaluation when a driver changes (new scale, new provider, new regulation).

## Checklist

- [ ] Two to five qualities chosen, and the rest explicitly deprioritised.
- [ ] Each has at least one scenario with a numeric response measure.
- [ ] At least one growth scenario exists.
- [ ] Sensitivity and tradeoff points are named, not just risks.
- [ ] Every quality claim has a verification method, or is labelled a hypothesis.
- [ ] The document says which quality was traded away for which.
