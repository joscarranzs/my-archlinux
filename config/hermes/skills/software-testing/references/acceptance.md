# Acceptance and release

Verification proves the system matches its specification. **Validation proves the specification
was worth matching.** Acceptance is where the second question gets an answer.

## Acceptance criteria, well formed

Each one checkable, in Given/When/Then shape or as a command:

```
Given a member with an expired card, when they try to renew,
then the renewal is refused with a message naming the card, and no charge is attempted.
```

Rules:

- One criterion per behaviour; a criterion with "and" in it is usually two.
- The negative case is part of the criterion, not an afterthought.
- For non-functional acceptance the criterion is a number under a condition ("p99 < 200 ms at
  50 rps").
- If it cannot be checked by a person or a command in minutes, rewrite it.

## Acceptance activities

| Activity | Question | Who |
| --- | --- | --- |
| Acceptance testing | Do the criteria pass on the real artefact? | Author or user |
| UAT | Can the intended user complete their actual task, on their data? | The user |
| Alpha / beta | Does it hold up with real usage? | A subset of users |
| Operational acceptance | Can it be run, backed up, restored, monitored? | Whoever operates it |
| Regulatory / contractual | Does it satisfy the standard or contract? | Auditor or client |

For a solo project, the first and fourth rows are the ones people skip and regret.

## The release gate

Before shipping, all of these must be true, and each is evidence, not intention:

- [ ] Acceptance criteria of the release scope verified on the artefact that ships.
- [ ] Regression suite green on that same artefact.
- [ ] Critical and high defects closed; medium ones listed with an accepted risk.
- [ ] Non-functional results recorded: latency, error rate, resource use, security checks.
- [ ] Migration rehearsed on a copy; rollback rehearsed or explicitly unavailable with a plan.
- [ ] Observability in place: a failure will be visible without a user reporting it.
- [ ] Known limitations written down for whoever receives it.
- [ ] Sign-off recorded with a name and a date.

## When to ship with known defects

Legitimate if all three hold: the defect is understood, its blast radius is bounded, and the cost
of waiting exceeds the cost of the defect. Write those three sentences down. "We'll fix it later"
is not a decision, it is a hope with a deadline.

## Post-release

- Watch the signals that indicate the change is behaving: error rate, latency, support noise.
- Compare against the pre-release baseline; a change with no baseline cannot be judged.
- Every escaped defect gets a regression test and, if it reached a user, a short postmortem
  (the `postmortem` template in `project-engineering`).

## Checklist

- [ ] Criteria are checkable, one behaviour each, negative cases included.
- [ ] Validation happened with the real user or real data, not just internal review.
- [ ] The release gate is evidence-based and written down.
- [ ] Known limitations and accepted risks are recorded with a name and a date.
- [ ] Post-release signals have a baseline to compare against.
