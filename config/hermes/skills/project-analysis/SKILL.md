---
name: project-analysis
description: "Use before committing to a project: viability, scope, risk."
version: 1.0.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [project-analysis, feasibility, requirements, risk, estimation, scope, stakeholders]
    category: software-development
    related_skills: [project-architecture, project-engineering]
---

# Project analysis

Analysis answers one question honestly: **should this be built, and what exactly is
"this"?** It happens before the commitment and stays alive during execution, because the
things it measures (scope, risk, resources, viability) move.

The failure mode is the optimistic one-pager: benefits asserted, costs guessed, risks
listed as "tight deadline", and a go decision that was made before the analysis started.

## When to Use

- Before committing time, money or a deadline to an idea.
- When a project is drifting and nobody can say whether the original case still holds.
- When scope grows and someone asks for "more" without a new feasibility check.
- When deciding between alternatives, including doing nothing.

## The analysis in four passes

1. **Problem and value** — what breaks or is lost today, for whom, measured. If the value
   cannot be stated in numbers or in a concrete avoided pain, the project is a preference.
2. **Feasibility** — technical, economic, legal, operational, schedule (TELOS). Each gets a
   verdict and the evidence behind it, not a feeling.
3. **Scope and requirements** — what is in, what is explicitly out, and how each item will
   be verified. Scope without exclusions is a promise to do everything.
4. **Risk and resources** — what can stop it, how likely, how bad, who owns the response,
   and whether the people and time exist.

Output is a short document plus a **go / no-go / go-with-conditions** decision that names
its conditions. Analysis that always concludes "go" is decoration.

## Right-sizing

| Situation | Depth |
| --- | --- |
| Personal tool, days of work | One page: problem, value, feasibility verdicts, top three risks |
| Personal project, weeks | TELOS with evidence, scope table, risk register, range estimate |
| Anything with money, users or contracts | Full case: alternatives, cost/benefit, legal constraints, risk ownership, exit criteria |

## Rules that keep it honest

- **Always cost the do-nothing option.** It is the baseline every benefit is measured
  against, and sometimes it wins.
- **State assumptions as assumptions**, each with the test that would confirm or kill it.
  An unlabelled assumption becomes a plan.
- **Every number carries its basis**: measured, benchmarked, vendor quote or guess. A guess
  is allowed; an unlabelled guess is not.
- **Requirements are checks, not wishes.** If it cannot fail a test, it is not a
  requirement (`references/requirements.md`).
- **Risk is a probability times an impact**, with an owner. "Risk: complexity" is a mood.
- **The estimate is a range** until the unknowns are resolved (`references/estimation.md`).
- **Re-open the analysis** when scope, deadline or resources change materially; a stale
  approval is worse than none, because it silences the question.

## Route

| Question | Reference |
| --- | --- |
| Can we build it, and is it worth it? | `references/feasibility.md` |
| What exactly is being built and how is it verified? | `references/requirements.md` |
| What can go wrong, how bad, who owns it? | `references/risks.md` |
| How long, how much, with what confidence? | `references/estimation.md` |
| Where these claims come from | `references/sources.md` |
| The blueprint that follows this analysis | `project-architecture` |
| Running and delivering it | `project-engineering` |

## Anti-patterns

| Symptom | What it means |
| --- | --- |
| Benefits in adjectives ("better UX") | No value case; the project is a preference |
| One cost number, no range | Cost was invented to match a budget |
| Requirements all Must | No prioritisation happened |
| Risk list with no owners or dates | Nobody is managing anything |
| "We'll figure out scope as we go" | Scope will be decided by whoever asks loudest |
| Analysis written after the decision | The document is a justification, not an analysis |

## Checklist

- [ ] The problem and its cost are stated with a number or a concrete pain.
- [ ] Do-nothing is costed and compared.
- [ ] TELOS verdicts exist, each with evidence.
- [ ] Scope has an explicit out-of-scope list.
- [ ] Every requirement has a check; every NFR has a number and a condition.
- [ ] Risks have likelihood, impact, owner and a treatment; a review date exists.
- [ ] The estimate is a range with its basis and the condition that would narrow it.
- [ ] The decision is written, with conditions and the date it must be revisited.
