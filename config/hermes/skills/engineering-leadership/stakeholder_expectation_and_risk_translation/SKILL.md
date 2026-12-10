---
name: stakeholder_expectation_and_risk_translation
description: Use when a technical risk must reach a non-technical reader.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Communication, Risk, Stakeholders, Status]
    category: engineering-leadership
    requires_toolsets: [file]
---

# Stakeholder expectation and risk translation

Converts engineering reality into what a non-technical reader can act on: impact on date, cost,
exposure, with one recommendation and one explicit ask. It does not simplify by omission and
does not use urgency as an argument.

## When to Use

- "explícale al cliente/lead por qué vamos tarde", "traduce el riesgo a negocio"
- A blocker, a security finding, or accumulated debt has to be escalated.
- Someone asks "¿esto afecta la fecha?" and the honest answer needs options.
- A status update has been read but not understood (the tell: the same questions return).

## Prerequisites

- The facts: what is blocked, since when, what it costs to fix, what happens if nothing is done.
- A decision the reader actually owns. Without a decision, this is an FYI, not an escalation.

## How to Run

```text
/stakeholder-expectation-and-risk-translation write the update on the auth delay for the client
```

## Quick Reference

| Block | Content |
|---|---|
| Status | On track / at risk / blocked, one line |
| Impact | Date delta, cost, exposure — as a range with a date |
| Cause | One sentence, no blame, no jargon |
| Options | 2–3, each with its consequence in the same units |
| Recommendation | One, with the reason it wins |
| Ask | What you need, from whom, by when |

## Procedure

1. **Lead with the status and the impact**, not with the history. The reader decides in the
   first five lines whether to keep reading.
2. **Quantify in their units**: days of delay and what ships without it, money, contracts at
   risk, customers affected. If a number is unknown, give the range and say what would narrow it.
3. **State the cause in one sentence** with no names. "The auth provider's API changed without
   a deprecation window" is a cause; "the team underestimated" is a verdict.
4. **Offer options, each priced the same way**: accept the delay, cut scope (name exactly what
   is cut), add people (and say when they would help — usually not this week).
5. **Recommend one.** A neutral list of options transfers the decision to the least informed
   person in the room.
6. **Make the ask explicit and dated**: "I need a decision on A vs B by Thursday; with no
   answer I will ship A and move the second item to the next cycle".
7. **Say what changed since the last update** and what you now know that you did not. Silent
   revisions destroy trust faster than bad news.
8. **Keep it to one page**, with the details in an appendix for whoever wants them.
9. **Never trade precision for comfort**: "probablemente llegamos" is worse than "llegamos el
   día 12 si el proveedor responde antes del 8".

## Pitfalls

- **Jargon as a shield** ("el pipeline de CI está flaky"): it reads as an excuse, not a status.
- **Options without a recommendation**, which is the most common way an escalation fails.
- **False precision** ("68.4% de probabilidad") where a range and a trigger would be honest.
- **Risk without a date or an owner**: it is a mood.
- **Burying the ask** on page two; the reader stops before it.
- **Blame**, which guarantees the next update is filtered.
- **Omitting the cost of doing nothing**, so the decision looks free.
- **Hiding a security issue** behind "hardening work". Name the class and the exposure; keep
  the exploit detail for the technical appendix.

## Verification

Give the text to someone outside the project and ask three questions: what is the status, what
is the date impact, what is being asked of them. If any answer needs a follow-up, the text is
not translated yet.
