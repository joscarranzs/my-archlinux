# Requirements

A requirement is a statement someone can check. Everything else — a wish, an adjective, a
priority — is input to the conversation, not a requirement.

## The four things a requirement must say

1. **Who** wants it and in what situation (role, context of use).
2. **What behaviour or capability** must exist, in observable terms.
3. **How it will be checked** (acceptance criterion: a command, a value, an observation).
4. **What it excludes** (the boundary: empty, wrong, huge, unauthorised).

Missing any of the four, it is not ready; it is a topic.

## Elicitation that works

- Start from the **decision the user makes**, not the screen they want. "A dashboard" usually
  means "I need to know within a minute whether the deploy broke something".
- Ask for the **last three times the problem happened**. Incidents produce requirements;
  hypotheticals produce features.
- Write the **negative space**: what must never happen (data loss, silent failure, double
  charge). It becomes constraints and tests, and it is cheapest to state now.
- Talk to whoever operates it. Operational reality is a requirement source.

## User stories and INVEST

Format: `As a <role>, I want <capability> so that <outcome>`. The third clause is the one
that survives contact with reality; empty, and the story is a task in disguise.

**INVEST** (Bill Wake, 2003) is the readiness test: Independent, Negotiable, Valuable,
Estimable, Small, Testable. Split by **behaviour**, never by layer — "backend story +
frontend story" is a dependency, not a split. A vertical slice works end to end.

## Prioritisation

- **MoSCoW** (Must / Should / Could / Won't-this-time) forces the "won't" list to exist. A
  backlog where everything is Must contains no decisions.
- Prefer **cost of delay** ordering to gut feel: what is lost per week of not having it.
  Break ties by risk, then effort.
- Keep the top of the backlog small and ready; the bottom stays coarse. Detail decays.

## Non-functional requirements

The ISO/IEC 25010:2023 product quality model is the checklist that stops qualities becoming
adjectives: functional suitability, performance efficiency, compatibility, interaction
capability, reliability, security, maintainability, flexibility, safety. Each becomes a
requirement only with a **number and a condition**:

- Bad: "it must be fast". Good: "p99 read latency under 200 ms at 50 rps on the production host".
- Bad: "it must be secure". Good: "no endpoint returns another account's rows, proven by a
  test that authenticates as A and requests B's id".

Pick the two or three characteristics this project trades against and state the trade;
maximising all nine produces something slow, expensive and unauditable.

## Traceability, lightly

Requirement → test → commit, one direction, no tool needed: put the requirement id in the
test name and in the commit body. Full traceability matrices are for regulated contexts; a
searchable string is enough everywhere else.

## When requirements change mid-project

They will. Late change is cheap **if batches are small** and expensive if not. In order:

1. Write what changed and why, dated, one line.
2. Delete or rewrite the acceptance criterion it contradicts — never leave both.
3. Re-check the tests; a stale test encodes a requirement nobody holds anymore.
4. Re-run the scope and schedule verdicts if the change is material.

## Checklist

- [ ] Every item has a role, a capability and an observable acceptance criterion.
- [ ] The negative space is written down.
- [ ] NFRs carry numbers and conditions.
- [ ] Each item passes INVEST; big items are split by behaviour.
- [ ] There is an explicit "won't do" list.
- [ ] Nothing in the list is a solution masquerading as a need.
