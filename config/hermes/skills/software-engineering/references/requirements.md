# Requirements

SWEBOK v4 KA1. A requirement is a statement someone can check. Everything else — a wish,

an adjective, a priority — is input to the conversation, not a requirement.

## The four things a requirement must say

1. **Who** wants it and in what situation (role, context of use).
2. **What behaviour or capability** must exist, in observable terms.
3. **How it will be checked** (acceptance criterion: a command, a value, an observation).
4. **What it excludes** (the boundary — what happens on empty, wrong, huge, unauthorised).

If any of the four is missing, the requirement is not ready; it is a topic.

## Elicitation that works

- Start from the **decision the user makes**, not from the screen they want. "I need a
  dashboard" usually means "I need to know whether the deploy broke anything in under a
  minute". The screen is one implementation of that.
- Ask for the **last three times the problem happened**. Concrete incidents produce
  requirements; hypotheticals produce features.
- Write the **negative space**: what must never happen (data loss, silent failure, a
  double charge). These become constraints and tests, and they are cheaper to state now.
- Talk to whoever operates it. Operational reality (who restarts it at 3am) is a
  requirement source, not an afterthought.

## User stories, done properly

Format: `As a <role>, I want <capability> so that <outcome>`. The third clause is the one
that survives contact with reality; if it is empty, the story is a task in disguise.

**INVEST** (Bill Wake, 2003) is the readiness test for a backlog item:

| Letter | Test |
| --- | --- |
| Independent | Can be scheduled without waiting for another story |
| Negotiable | Describes the need, not a frozen solution |
| Valuable | Someone would pay for it / use it |
| Estimable | Small enough to have an opinion about size |
| Small | Fits in a short cycle; if not, split by workflow step or by rule |
| Testable | Has an acceptance criterion that can fail |

Splitting rule: split by **behaviour**, never by layer ("backend story + frontend story"
is not a split; it is a dependency). Vertical slices: one rule, end to end, working.

## Prioritisation

- **MoSCoW** (Must / Should / Could / Won't-have-this-time) is the cheapest tool that
  forces the "won't" list to be explicit. A backlog with everything in Must is a backlog
  with no decisions in it.
- Prefer **cost of delay** ordering to gut feel: what breaks or is lost per week of not
  having it. Ties are broken by risk, then by effort.
- Keep the top of the backlog small and ready; keep the bottom coarse. Detail decays —
  refining items nobody will build this month is waste.

## Non-functional requirements

Use the ISO/IEC 25010:2023 product quality model as the checklist so qualities do not
vanish into adjectives: functional suitability, performance efficiency, compatibility,
interaction capability, reliability, security, maintainability, flexibility, safety.
Each one becomes a requirement only when it has a **number and a condition**:

- Bad: "it must be fast".
- Good: "p99 read latency under 200 ms at 50 rps on the production host".
- Bad: "it must be secure".
- Good: "no endpoint returns another account's rows, verified by a test that logs in as A
  and requests B's id".

Pick two or three characteristics this project trades against and state the trade. Trying
to maximise all nine is how products end up slow, expensive and unauditable.

## Traceability, lightly

Requirement → test → commit, in one direction, without a tool if a naming convention does
it: put the requirement id in the test name and in the commit body. Full traceability
matrices are for regulated contexts; a searchable string is enough everywhere else.

## When requirements change

They will. The Agile position (Agile Manifesto, principle 2) is that late change is a
competitive advantage, not a defect — the defence is **small batches**, so a change costs
days rather than a quarter. When a requirement changes after work started:

1. Write down what changed and why (one line, dated).
2. Delete or rewrite the acceptance criterion it contradicts — do not leave both.
3. Re-check the affected tests; a stale test encodes a requirement nobody holds anymore.

## Checklist

- [ ] Every item has a role, a capability and an observable acceptance criterion.
- [ ] The negative space is written (what must never happen).
- [ ] Non-functional requirements carry numbers and conditions.
- [ ] Each item passes INVEST; big items are split by behaviour, not by layer.
- [ ] There is an explicit "won't do" list.
- [ ] Nothing in the backlog is a solution masquerading as a need.
