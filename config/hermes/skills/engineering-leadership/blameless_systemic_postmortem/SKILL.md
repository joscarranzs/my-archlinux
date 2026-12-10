---
name: blameless_systemic_postmortem
description: Use when an incident needs barriers, not blame.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Postmortem, Incidents, Systemic, Process]
    category: engineering-leadership
    requires_toolsets: [file, terminal]
---

# Blameless systemic postmortem

Turns an incident into structural change: timeline, contributing factors, the barriers that
should have caught it, and actions that alter systems. It does not find the cause of a bug
(`root_cause_debugging`) and does not write the fix; it asks why the organisation let it reach
production and stay there.

## When to Use

- "postmortem", "análisis del incidente", "que no vuelva a pasar"
- After any outage with customer impact, data loss, or a security event.
- After a near-miss that was one alert away from being an incident.
- When the proposed lesson is "tener más cuidado".

## Prerequisites

- Logs, deploy history, alert history and the on-call timeline with timestamps in one zone.
- The people involved, willing to describe what they saw — which requires the rules below.

## How to Run

```text
/blameless-systemic-postmortem write the postmortem for yesterday's checkout outage
```

## Quick Reference

| Section | Must contain |
|---|---|
| Summary | What broke, for whom, for how long, in 3 lines |
| Impact | Users, revenue, data, SLA — numbers |
| Timeline | Timestamps, actions, decisions, who knew what when |
| Contributing factors | Plural, systemic, ordered by leverage |
| Barriers | Which prevent/detect/mitigate barriers existed and which failed |
| Actions | Owner, date, type (prevent/detect/mitigate), verification |
| Follow-up | Where the actions are tracked and when they are reviewed |

## Procedure

1. **Fix the timeline first**, from logs and chat, not from memory. Every entry: time, event,
   who acted, what information they had. Gaps in the timeline are themselves a finding.
2. **Quantify impact** with numbers: minutes, requests failed, customers, money, rows affected.
3. **Ask the second story**: given what the actor could see at that moment, why was their action
   reasonable? If it was reasonable, the system invited the error — that is the finding.
4. **Collect contributing factors in the plural.** Single root cause is a story, not an
   analysis: config default + missing validation + alert that fired to nobody + deploy at peak.
5. **Walk the barriers explicitly**: what should have prevented it (review, validation, tests),
   detected it (alert, canary, reconciliation), mitigated it (flag, rollback, circuit breaker).
   Name the one that failed and why it existed at all.
6. **Write actions that change systems**, not people: a constraint, a default, a check, an
   alert with a threshold, a flag with an owner. "Be more careful" and "add documentation" are
   not actions; if documentation is the answer, name the check that enforces it.
7. **Classify each action** as prevent / detect / mitigate, and give it an owner and a date. An
   action with no owner is a wish; a postmortem with no detect action is incomplete.
8. **Set the review date** and put the actions in the tracker the team actually uses. The
   postmortem is done when the actions are closed, not when the document is written.
9. **Publish it**, with secrets and customer data redacted. An internal-only postmortem teaches
   only the people who already knew.
10. **Close the loop**: state what changed in the system, and what risk you consciously accepted.

## Pitfalls

- **"Human error" as the conclusion.** Humans are always involved; the question is what made
  the error easy and the consequence large.
- **One root cause** for a systemic failure: it flatters the investigation and misses the fix.
- **Actions that are documentation** with no enforcement, which is how the same incident
  returns in a year with a newer team.
- **No detection review**: "we found it in 4 hours" is usually the biggest available win.
- **Timeline from memory**, which quietly rewrites history in the author's favour.
- **Severity inflation or deflation** to fit the narrative; quote the SLA numbers.
- **Blame in passive voice** ("the config was changed") — either name the system or name the
  fact, not a vague agent.
- **Publishing the fix but not the lessons**, so only the team that was on call learns.

## Verification

Every action has an owner, a date and a type; at least one action is detect and one is
prevent. Impact has numbers, and a search of the document finds no personal blame. Follow-up
review date is in the calendar, not in the text.
