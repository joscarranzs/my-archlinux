# The programme

Tools produce findings; a programme turns them into a system that is harder to break next month.
Without this file, the rest is noise generation.

## Triage, in four questions

1. **Is it real?** Reproduce it. A finding you cannot reproduce is a lead, not a finding.
2. **Is it reachable?** Which endpoint, which role, which configuration. Unreachable flaws are
   inventory, not risk.
3. **What is the impact here?** Data, money, availability, reputation — in this system's terms.
4. **Who owns it and by when?** No owner, no finding; it is a wish.

## Deduplication and grouping

- Group by **root cause**, not by payload: forty injection points from one string-built query is
  one fix and one ticket.
- Keep the individual evidence inside the group so the fix can be verified per path.
- Track which controls are systematically missing: the pattern is the finding, the instances are
  its symptoms.

## False positives

- Record them, with the reason, so they are not re-triaged next run.
- Baseline them in the tool if it supports it; do not lower the severity threshold globally —
  that hides the real findings too.
- A false-positive rate above roughly half means the tool or its configuration is wrong, and a
gate people disable is worse than no gate.

## Remediation SLA

| Priority | Fix within | Interim measure |
| --- | --- | --- |
| Critical | 24–72 h | Disable the feature or the endpoint; treat as incident |
| High | Next release, ≤ 2 weeks | WAF rule, tighter auth, monitoring |
| Medium | 1–3 months | Scheduled with an owner |
| Low | Backlog, batched | Accepted with a note |

An SLA without an owner is a calendar entry. An accepted risk without a name and a date is a gap
nobody is managing.

## Verification of fixes

- Re-run the original reproduction: it must now fail to exploit.
- Add a **regression test** in the normal suite for every real finding. This is what stops the
  same class of bug from returning with the next feature.
- Check the fix removed the **class**, not the payload: allow-list input rather than blocking the
  one string the scanner used.

## Metrics worth tracking

- Open findings by priority and age (age is the honest one).
- Mean time to remediate, per priority.
- Findings introduced vs found in new code — if new code keeps adding them, the fix is a lint
  rule or a review checklist, not more scanning.
- Re-test pass rate.

## Cadence

| Frequency | Activity |
| --- | --- |
| Every commit | secret scan; SAST on the diff |
| Every build | SCA with a lockfile; fail on new critical reachable advisory |
| Every release | authenticated DAST on staging; dependency report |
| Monthly | dependency refresh, review of accepted risks |
| Per milestone | human engagement on the changing surface |
| After an incident | re-test the exploited path; update the threat model |

## Making it survive contact with a busy week

- **Fail on new, baseline the old.** New code cannot add findings; legacy findings get a dated
  plan.
- **One gate, one message.** If CI fails, the message says exactly what to fix.
- **Small, continuous** beats quarterly heroics: a scan per commit is a habit, a scan per quarter
  is a crisis.
- **Write down what you are not scanning** — generated code, vendored trees, third-party scripts —
  so the coverage claim stays honest.

## Checklist

- [ ] Every finding has a root-cause group, an owner and a date.
- [ ] False positives recorded; thresholds not lowered globally.
- [ ] SLAs defined per priority, with interim mitigations for criticals.
- [ ] Fixes re-tested and pinned by a regression test.
- [ ] New-findings gate on; legacy baseline with owners.
- [ ] Coverage gaps written down (what is not scanned).
- [ ] Metrics reviewed on a cadence, especially age.
