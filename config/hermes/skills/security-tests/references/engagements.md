# Engagements

A penetration test without written scope is a liability, not an assessment. PTES (Penetration
Testing Execution Standard) describes the seven phases that make an engagement legitimate and
useful.

## The seven phases (PTES)

1. **Pre-engagement interactions** — scope, objectives, rules of engagement, legal authorisation,
   contacts, windows, out-of-scope assets, data handling.
2. **Intelligence gathering** — passive and active recon on the target only.
3. **Threat modelling** — which assets matter, which attacker, which paths. This is what turns a
   scan into an assessment.
4. **Vulnerability analysis** — identify and confirm weaknesses, prioritise reachable ones.
5. **Exploitation** — prove impact with the minimum action required.
6. **Post-exploitation** — establish what an attacker would reach next (lateral movement, data
   access), strictly inside the agreed limits.
7. **Reporting** — findings with reproduction, impact, evidence and remediation.

## Rules of engagement, minimum written content

- **Authorisation**: who signs, for which assets, for what actions, valid between which dates.
- **Scope**: hosts, domains, APIs, accounts, environments. Explicitly list what is **out**.
- **Window**: allowed hours, blackout periods, rate limits.
- **Constraints**: no destructive tests, no persistence, no data exfiltration beyond proof, no
  third-party systems, no social engineering unless agreed.
- **Contacts**: technical contact who can be reached during the test, and the escalation path if
  something breaks.
- **Data handling**: what is collected, where it is stored, when it is destroyed, how it is
  transmitted.
- **Deliverables and dates**: report shape, debrief, re-test window.

For your own systems, the same discipline applies in miniature: write the scope, the window and
what you will not do, before starting. It prevents the classic self-inflicted outage.

## Severity and scoring

Use CVSS as the common language (base metrics: attack vector, complexity, privileges required,
user interaction, and the CIA impact of the exploited component), and convert to a business
priority with **exploitability in this context** and **data sensitivity**. A remote,
unauthenticated, cross-tenant read outranks a local-only issue with a higher raw score.

| Priority | Meaning | Typical response |
| --- | --- | --- |
| Critical | Remote, no auth, data or code execution reachable | Fix or disable now; treat as incident |
| High | Auth needed but broad impact, or auth bypass | Fix before next release |
| Medium | Limited impact or conditions hard to meet | Scheduled, with an owner |
| Low | Information disclosure, hardening | Batch with other changes |
| Info | Observation | Decide, don't accumulate |

## Report shape

```
1. Executive summary — state of the system in business terms, 10 lines
2. Scope and method — what was tested, when, how, and what was excluded
3. Findings, ordered by priority, each with:
   - title, severity, affected asset
   - reproduction as a request sequence
   - observed evidence (response, screenshot, log line)
   - impact in business terms (what an attacker gains)
   - root cause (the class, not the payload)
   - remediation, specific enough to implement
4. Positive observations — controls that worked, so they are not removed later
5. Re-test plan
```

## During the engagement

- Log every request that could be destructive; ask before anything with side effects.
- Stop and call the contact if a test risks data or availability.
- Keep evidence minimal: enough to prove impact, nothing more.
- Note what you did **not** test, and why. The gaps are part of the result.

## After

- **Re-test** the fixes; an unre-tested fix is an assumption.
- Add a regression test for each real finding, in the normal suite.
- Update the threat model with what the engagement revealed; that is where the next test starts.

## Checklist

- [ ] Written authorisation, scope, window and out-of-scope list.
- [ ] Threat model chosen before scanning.
- [ ] Exploitation limited to proving impact.
- [ ] Severity mapped to context, not raw score only.
- [ ] Report has reproduction, evidence, impact and fix per finding.
- [ ] Scope gaps stated.
- [ ] Fixes re-tested and covered by regression tests.
