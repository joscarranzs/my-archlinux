---
name: project-architecture
description: "Use when defining a system's blueprint before coding."
version: 1.0.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [architecture, design, viewpoints, quality-attributes, adr, boundaries, blueprint]
    category: software-development
    related_skills: [project-analysis, project-engineering, clean-code]
---

# Project architecture

Architecture is the set of decisions that are **expensive to reverse**: where the boundaries
are, which way dependencies point, who owns each fact, what technology carries the load, and
which rules the code must obey. It is a blueprint, not a picture: it exists so the first
thousand lines land in the right place.

The failure mode is the diagram nobody can act on: boxes with no responsibilities, arrows
with no protocol, a technology list with no rationale. A blueprint is useful only if it
answers questions the implementer will actually have next week.

## When to Use

- Before writing code for anything larger than a script.
- When a change crosses a boundary, or the boundary is being questioned.
- When a quality goal (latency, availability, security, cost) needs a structural answer.
- When onboarding someone, or when the system has outgrown one person's memory.

## The blueprint in five decisions

1. **Components and responsibilities** — what each part owns, in one sentence each.
2. **Communication** — who talks to whom, in which direction, with what contract and what
   failure behaviour.
3. **Technology and constraints** — the stack chosen, and the rule that justifies it
   (licence, team skill, operational cost, regulation).
4. **Quality attributes** — the two or three that drive the structure, each as a measurable
   scenario. These are what the architecture is *for*.
5. **Rules of construction** — the conventions the code must follow: naming, layering,
   dependency direction, error handling, and what is forbidden.

Everything else (patterns, frameworks, diagrams) is in service of those five.

## How to produce it

1. **Collect stakeholders and concerns** (ISO/IEC/IEEE 42010): users, operators, acquirers,
   owners, developers, maintainers. Each concern must be framed by at least one viewpoint,
   or the architecture silently ignores it.
2. **Write the quality scenarios first**, not the diagram. "p99 < 200 ms at 50 rps" decides
   more structure than any pattern name.
3. **Choose the smallest structure that satisfies them.** A single process with clear modules
   beats services until independent failure domains or independent scaling are real.
4. **Record irreversible decisions as ADRs**, with the negative consequences listed.
5. **Draw at the level the question needs** (C4 context / container / component), dated, with
   what it deliberately omits.
6. **Re-evaluate when a driver changes**, not when someone dislikes the diagram.

## Route

| Question | Reference |
| --- | --- |
| How do I document this without writing a 200-page spec? | `references/architecture-description.md` |
| Which qualities drive the structure, and how do I test the claims? | `references/quality-attributes.md` |
| Where do boundaries go, which style, which direction? | `references/boundaries-and-styles.md` |
| A decision needs recording | `templates/adr.md` |
| A starting skeleton for the document | `templates/architecture-doc.md` |
| Where these claims come from | `references/sources.md` |

## Rules

- **Quality attributes are measurable or they are wishes.** "Modifiable" is not a
  requirement; "a new payment provider is a one-file change" is.
- **One writer per fact.** If two components can write the same data, the boundary is wrong
  and every bug from then on is a race condition.
- **Dependency direction is a rule, not a preference.** Domain knows nothing about UI, HTTP
  or the driver; imports that point backwards are drift even when tests are green.
- **Technology is chosen against constraints**, and the losing options are named. A stack
  with no rejected alternative is fashion.
- **Design for deletability.** A module you can remove without a migration is a good module.
- **No extension point without a caller.** Over-engineering is a reviewable defect.
- **The blueprint is versioned with the code**, in the repo, in Markdown. A wiki page is
  where architecture goes to die.

## Anti-patterns

| Symptom | Real problem |
| --- | --- |
| Services everywhere, one deployable needed | Distributed system for a single-user load |
| Shared database between components | No owner per fact |
| A generic "framework" layer for one caller | Abstraction invented before variation |
| Every decision "TBD" | Nobody is accountable for structure |
| Diagram older than the code | Architecture drifted, silently |
| Approved by hierarchy, never used by developers | Documentation aimed at the wrong stakeholder |

## Checklist

- [ ] Every component has a one-sentence responsibility and an owner of its data.
- [ ] Communication is specified with direction, contract and failure behaviour.
- [ ] Two or three quality scenarios with numbers drive the structure.
- [ ] Irreversible decisions have an ADR with costs listed.
- [ ] Construction rules are written somewhere a developer will read them.
- [ ] The diagram answers a question, is dated, and says what it omits.
- [ ] There is a written non-goal list.
