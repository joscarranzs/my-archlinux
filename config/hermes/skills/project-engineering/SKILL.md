---
name: project-engineering
description: "Use to plan, run and deliver a project end to end."
version: 1.0.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [engineering, project-management, execution, delivery, process, operations, maintenance, evm]
    category: software-development
    related_skills: [project-analysis, project-architecture, clean-code, code-review]
---

# Project engineering

This is the discipline of turning an idea into a working system **and keeping it working**:
slicing the work, sequencing it, measuring real progress instead of reported progress,
supervising its technical execution, and delivering it inside the agreed scope, time, cost and
quality — or renegotiating one of those four explicitly.

It is the difference between a project that ships and a project that is 90% done for six
months. The mechanics are unglamorous: small slices, visible state, one source of truth per
fact, and a delivery path rehearsed often enough to be boring.

The failure mode is **activity substituting for progress**: busy people, green dashboards,
"90% complete" for three weeks, nothing deployed.

## When to Use

- Turning an approved analysis into a plan with order, owners and dates.
- Running the work: sequencing, coordination, unblocking, supervising quality.
- Deciding whether a project is on track, and saying so before it is obvious.
- Setting up the path to production (CI/CD), operating what shipped, and evolving it.

## The control loop

1. **Decompose** into deliverable-oriented pieces (WBS). If it is not in the breakdown, it is
   not in the project.
2. **Sequence** by dependency and risk: the riskiest assumption and the thinnest end-to-end
   slice come first, because that is when change is still cheap.
3. **Staff and own**: every piece has one accountable name (RACI, not a committee).
4. **Baseline**: scope, schedule and cost get a written baseline. A baseline is what makes
   "late" a measurable statement instead of an opinion.
5. **Measure objectively**: earned value on finished work, deployment frequency, cycle time
   — never percent-complete estimates that nobody can verify.
6. **Control changes**: a change to scope, date or cost goes through one decision point, in
   writing, with its effect on the others stated.
7. **Close**: what shipped, what did not, what was learned, what debt was taken.

## Right-sizing

| Situation | Machinery that pays | Machinery that is theatre |
| --- | --- | --- |
| Solo, days | A task list, trunk commits, one deploy command | WBS, EVM, RACI, status reports |
| Solo, deployed and used | WBS-lite, cycle time, CI/CD, runbooks, incident notes | Formal gates, capacity planning |
| Small team | WBS + owners, weekly status with variances, change control, DoD | Separate QA gate, story-point accounting |
| Contract or stakeholder money | Full EVM, risk register reviewed on cadence, formal acceptance | Velocity charts nobody trusts |

## Route

| Question | Reference |
| --- | --- |
| WBS, sequencing, EVM, RACI, change control, status | `references/execution-control.md` |
| Which process, and how much of it | `references/process.md` |
| Getting changes to production safely | `references/delivery.md` |
| Running it after it ships | `references/operation.md` |
| Evolving and paying down debt | `references/maintenance.md` |
| A weekly status format that says something | `templates/status-report.md` |
| Where these claims come from | `references/sources.md` |

Upstream: `project-analysis` (should this exist), `project-architecture` (the blueprint).
Code-level craft: `clean-code`. Pre-merge gate: `code-review` and `software-testing`.

## Supervision rules

- **Objective progress only.** Earn value on finished, verifiable work. A task is done when
  its acceptance check passes, not when the author feels good about it.
- **One source of truth per fact**: one backlog, one baseline, one version number, one config
  source, one owner per risk.
- **Small batches**: shorten the distance between commit and user; every practice that
  shortens it is right more often than not.
- **Escalate early and in numbers.** A date you will miss is information on day 10 and a
  betrayal on day 40.
- **Quality is a delivery constraint, not a phase.** Definition of done is written once and
  applied to every slice.
- **Never invent a measurement.** If a number was not observed, it is a hypothesis; label it.
- **Decisions decay**: record them (ADR), re-open them when the context changes.

## Anti-patterns

| Symptom | Real problem | Fix |
| --- | --- | --- |
| "90% done" for three weeks | Progress measured by self-report | Earn value on finished work |
| Everything is priority one | No prioritisation, no cost of delay | MoSCoW + explicit won't list |
| Deploy needs a war room | Manual, big-bang, unrehearsed release | `delivery.md` |
| Endless stabilisation before release | Batch too large | Slice smaller, ship behind a flag |
| Retrospectives with no changes | Ritual without ownership | One action, one owner, next cycle |
| The rewrite starts before the tests | No baseline to compare against | `clean-code` refactoring loop |

## Definition of done for a slice

- Acceptance check passes, by test or recorded command.
- Tests added or updated; suite green.
- Formatter and linter clean; no dead code or debug output.
- Deployed, or parked with a written note of where it stops and why.
- Whoever operates it can run it from the runbook.
