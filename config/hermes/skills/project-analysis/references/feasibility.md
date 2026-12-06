# Feasibility

The question is not "can we technically do it" but "does this survive contact with money,
law, operations and the calendar". **TELOS** (Technological, Economic, Legal,
Organizational, Schedule) is the standard five-way split; use it as a checklist with a
verdict per axis.

## The five axes

| Axis | Question | Evidence that counts |
| --- | --- | --- |
| Technological | Do the tools, skills and integrations exist? | A spike or prototype that ran, not a vendor page |
| Economic | Is the benefit worth the total cost? | Cost model with ranges, benefit in money/time/risk |
| Legal | Are we allowed? | Licence, data-protection, contract terms, jurisdiction |
| Organizational | Can this be operated by the people who will own it? | Named owner, skills, support capacity |
| Schedule | Does the deadline survive the uncertainty? | Estimate range vs fixed date, plus a buffer |

A single "no" is not automatically fatal, but it must be written down as a condition, a
mitigation or an explicit acceptance. A silent "no" is how projects die in month four.

## Technological feasibility

- Name the **two riskiest technical assumptions** and test them first, cheaply: the
  integration that might not exist, the data that might be unusable, the performance that
  might not hold.
- A prototype answers questions; it is deleted afterwards. Promote the knowledge, not the
  code.
- "It works in a demo" is not feasibility, it is a demo. Feasibility is the same thing
  working with real volume, real auth and real failure.

## Economic feasibility

- **Total cost of ownership**, not build cost: hosting, licences, dependency updates,
  maintenance attention, on-call, migration, training. A cheap build with an expensive
  operation is expensive.
- Benefit in one of three currencies: money saved or earned, time saved, risk avoided.
  If none of the three can be quantified, say so and treat the project as discretionary.
- Simple tools, applied honestly:

| Measure | Formula | Reads as |
| --- | --- | --- |
| Payback | cost ÷ benefit per period | Periods until the investment returns |
| ROI | (benefit − cost) ÷ cost | Return over the horizon, as a ratio |
| Break-even point | fixed cost ÷ (price − variable cost) | Units or months needed to stop losing |

- Compare against **do-nothing** and against the **cheapest alternative that removes 80% of
  the pain**. The second comparison kills more projects than the first.

## Legal and compliance

- Which **licences** does each dependency impose (copyleft vs permissive, attribution,
  commercial restrictions)?
- Which **data** is involved: personal, health, financial, third-party. Personal data turns
  a hobby project into a regulated one, with retention, deletion and breach obligations.
- Which **contract or standard** applies if the output is delivered to someone: acceptance
  criteria, warranty, accessibility, sector regulation.
- Record the verdict with the source of the rule (law, contract, licence text). A legal
  "I think it's fine" is a risk with an owner, not a conclusion.

## Organizational feasibility

- **Who operates this after it ships?** If the answer is "nobody yet", that is the project's
  real blocker.
- Skills: which parts need knowledge that does not exist in the team? Training, hiring and
  outsourcing are costs and schedule risks, not footnotes.
- Capacity: does the plan assume attention that is already committed elsewhere? Overlapping
  projects is the most common cause of "we estimated right but delivered late".

## Schedule feasibility

- Put the estimate range next to the deadline (see `estimation.md`). If the deadline falls
  outside the optimistic end of the range, the deadline is the finding.
- Identify the **critical path**: the longest chain of dependent work. Adding people to it
  does not shorten it (Brooks); cutting its scope does.
- Options when schedule is infeasible, in order of preference: cut scope, move the date,
  add money, accept lower quality — and never "work harder", which is the option that fails
  silently.

## The business case, one page

```markdown
# <Project> — business case (YYYY-MM-DD)

## Problem
<what breaks or is lost today, for whom, measured>

## Options considered
1. Do nothing — <cost of the status quo>
2. <cheapest sufficient option> — <cost, benefit>
3. <proposed option> — <cost, benefit>

## Verdict per TELOS axis
| Axis | Verdict | Evidence |

## Decision
Go / No-go / Go with conditions: <conditions, owner, review date>

## Assumptions
| Assumption | How it gets tested | When |
```

## Checklist

- [ ] Every TELOS axis has a verdict backed by evidence, not opinion.
- [ ] Total cost of ownership, not build cost.
- [ ] Do-nothing and the cheapest alternative are both costed.
- [ ] Licences and personal data are named explicitly.
- [ ] The operator of the finished thing has a name.
- [ ] The schedule verdict compares a range against the date.
- [ ] The decision is one of three, with conditions and a review date.
