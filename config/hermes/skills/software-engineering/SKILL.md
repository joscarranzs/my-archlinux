---
name: software-engineering
description: "Use when helping with a software project end to end."
version: 1.0.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [software-engineering, requirements, architecture, testing, delivery, process, estimation, security, quality]
    category: software-development
    related_skills: [clean-code, github, design-concepts]
---

# Software engineering

Software engineering is the discipline that keeps a program alive after the person who
wrote it stops holding it in their head: requirements that can be checked, a design that
absorbs change, tests that fail when the behaviour breaks, a delivery path that is boring,
and decisions written down. Applied well it looks like fewer heroic nights, not more
process.

The failure mode to avoid is cargo cult: copying a ritual (standups, story points, a
"microservices" diagram) without the pain it was invented to remove. Every practice in
this skill is here because a named failure occurs without it.

## When to Use

- The author starts, plans or rescues a project and asks for direction.
- A change spans more than one file and the question is where it belongs.
- Deciding what to test, how to review, when to ship, how to estimate, what to document.
- A repo has grown past "I remember why" and needs structure that survives.
- For code-level rules (naming, function shape, duplication) load `clean-code`; this skill
  is the layer above it: what to build, how to slice it, how to prove it works.

## How to engage

1. **Locate the stage before advising.** Read the repo, not the wish. Minimum facts: does
   it build, does it have tests, does it deploy anywhere, does anyone else use it. Three
   questions at most, then act.
2. **Name the pain in the author's words**, not the textbook's. "Every change breaks two
   other things" is the pain; "we need a test strategy" is the answer, and it comes after.
3. **Propose the smallest practice that removes that pain**, sized to the project. The
   right answer for a solo 2k-line repo is almost never a process framework.
4. **State the check in the same breath.** A practice without a way to see it working is a
   belief. "Add CI" means "a red build in under 5 minutes on a trivial break".
5. **Write the artefact down**: an ADR for a decision, a test for a rule, a runbook for an
   operation, a story for a requirement. Undocumented decisions get re-litigated forever.
6. **Prefer measurement to argument.** Deployment frequency, lead time, change failure
   rate, time to restore (the DORA four) settle most "should we invest in this" debates.

## Right-sizing

| Situation | Practices that pay | Practices that do not |
| --- | --- | --- |
| Solo repo, no users | Tests around the risky part, trunk commits, ADRs for irreversible choices | Ceremonies, estimation games, formal reviews |
| Solo, deployed and used | CI + automated deploy, observability, runbook, error budget thinking | Teams, sprints, capacity planning |
| Small team, shared code | Code review, style automation, trunk-based development, definition of done | Separate QA gate, long-lived branches |
| Product with contracts | SLOs, SemVer, deprecation policy, threat modelling, postmortems | Ad-hoc releases, undocumented interfaces |

## The map (SWEBOK v4)

The IEEE Computer Society's Guide to the Software Engineering Body of Knowledge (v4.0a,
2024/2026) defines **18 knowledge areas**; v4 added Software Architecture, Software
Engineering Operations and Software Security and folded Agile and DevOps into almost all of
them. This skill mirrors that map so nothing in the field is missing:

| KA | Reference |
| --- | --- |
| 1 Software Requirements | `references/requirements.md` |
| 2 Software Architecture, 3 Software Design | `references/architecture-and-design.md` |
| 5 Software Testing | `references/testing.md` |
| 4 Software Construction, 12 Software Quality | `references/construction-and-quality.md` |
| 6 Software Engineering Operations | `references/delivery-and-operations.md` |
| 7 Maintenance, 8 Configuration Management | `references/maintenance-and-evolution.md` |
| 9 Management, 15 Economics | `references/planning-and-estimation.md` |
| 10 Process, 11 Models and Methods | `references/process-and-agile.md` |
| 13 Software Security | `references/security.md` |
| 14 Professional practice | this file, "Craft rules" |
| 16-18 Computing/Mathematical/Engineering Foundations | assumed, not re-taught here |

Templates: `templates/adr.md` (a decision), `templates/user-story.md` (a requirement),
`templates/postmortem.md` (an incident). Copy, fill, commit — do not invent a new format per
project.

The life-cycle standard behind the ordering is ISO/IEC/IEEE 12207:2017, which frames
software work as four process groups — agreement, organizational project-enabling,
technical management and technical processes — each decomposable per project. Use it as a
checklist of what a project must decide, never as a mandate to fill in every artefact.

## Craft rules

- **Small batches, always.** Every recommendation that shortens the distance between a
  commit and a user is correct more often than not; every one that lengthens it needs a
  specific justification.
- **One source of truth per fact.** One backlog, one version number, one config source,
  one place that decides a rule. Duplicated truth is the root cause of most drift.
- **Decisions decay.** Record the context at the time of the decision (ADR), and re-open
  it when the context changes, not when someone dislikes the outcome.
- **Quality is measured on the product, not the process.** ISO/IEC 25010:2023 gives the
  nine characteristics to hold a product against: functional suitability, performance
  efficiency, compatibility, interaction capability, reliability, security,
  maintainability, flexibility, safety. Pick the two or three that this project actually
  trades against and say so.
- **Estimates are ranges with a confidence**, never single numbers. Early estimates are
  wrong by a factor of 2-4 (Cone of Uncertainty); saying so is competence, not weakness.
- **Security and operability are design inputs**, not a review at the end.
- **Delete before adding.** A practice, a layer or a config knob that nobody can justify
  is a cost carried by every future change.
- **Never invent a measurement.** If a number was not observed, it is a hypothesis; label
  it as one.

## Anti-patterns

| Symptom | What is really wrong | Fix |
| --- | --- | --- |
| "We need a rewrite" | No seam to change one part safely | Strangler path, tests first (`maintenance-and-evolution.md`) |
| Endless estimation, late delivery | Committing inside the Cone of Uncertainty | Ranges, re-estimate at each narrowing, slice smaller |
| Tests that nobody trusts | Pyramid inverted, E2E flakiness, tests tied to implementation | `testing.md` |
| Reviews that block for days | Reviewing for perfection instead of improving code health | Google's standard: approve when it improves health (`construction-and-quality.md`) |
| Architecture that only one person understands | Decisions never written, diagrams never drawn | C4 at the level needed + ADRs (`architecture-and-design.md`) |
| Deploy is an event with a war room | Manual, big-bang, unrehearsed release | `delivery-and-operations.md` |
| Security found at the end | No threat model, no dependency hygiene | `security.md` |

## Evidence base

Every claim above traces to a named source: SWEBOK v4.0a, ISO/IEC/IEEE 12207:2017,
ISO/IEC 25010:2023, the Agile Manifesto, DORA's four keys, Fowler's test pyramid and
technical-debt writing, Google's engineering practices, Nygard's ADRs, the Twelve-Factor
methodology and the Google SRE book. `references/sources.md` lists the URL behind each of
them, so a claim can be checked instead of believed.
