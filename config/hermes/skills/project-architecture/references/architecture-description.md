# Architecture description

Two reference frames, complementary: **ISO/IEC/IEEE 42010** tells you what a description must
cover and why; **arc42** gives you the twelve compartments to put it in. Neither requires a
particular tool, and both are explicitly "fill what matters".

## What 42010 requires you to think about

- **Stakeholders** to consider: users, operators, acquirers, owners, suppliers, developers,
  builders, maintainers.
- **Concerns**: purposes of the system, suitability of the architecture for them, feasibility
  of construction and deployment, risks and impacts across the life cycle, maintainability
  and evolvability.
- **Viewpoints**: a set of conventions for one kind of view. Each concern must be framed by
  at least one viewpoint — otherwise that concern is documented nowhere.
- **Views**: one per viewpoint, each covering the whole system from that angle, with known
  issues recorded.
- **Correspondences**: how elements of one view map to another, and the inconsistencies you
  already know about. Naming them is what makes a multi-view document trustworthy.
- **Rationale**: why this architecture, and evidence that alternatives were considered.

Practical read: for a small system, one page of context + one of building blocks + one of
runtime + a quality table + a decision list satisfies the spirit of all of it.

## arc42, the twelve compartments

| § | Section | What goes in it |
| --- | --- | --- |
| 1 | Introduction and goals | Requirements extract, stakeholders, the top 3–5 quality goals |
| 2 | Constraints | Technical, organizational, legal, budget, deadline |
| 3 | Context and scope | The system as a black box and its external interfaces |
| 4 | Solution strategy | The fundamental decisions that shape everything else |
| 5 | Building block view | Static decomposition: black boxes, then white boxes one level down |
| 6 | Runtime view | A handful of scenarios showing how blocks interact, including failure |
| 7 | Deployment view | Infrastructure and the mapping of software onto it |
| 8 | Crosscutting concepts | Domain model, persistence, errors, logging, security rules |
| 9 | Architecture decisions | ADRs for expensive, risky or contentious choices |
| 10 | Quality requirements | Quality tree plus concrete scenarios |
| 11 | Risks and technical debt | Known problems, with the plan or the acceptance |
| 12 | Glossary | One definition per domain term |

Rules of use, from the arc42 authors themselves: **everything is optional**, the order is
optimised for reading, and you write the sections you need in whatever order makes sense.
Start with context (§3) and the quality goals (§1.2) more often than not.

## C4, for the diagrams

Four zooms, notation-independent:

| Level | Shows | Audience |
| --- | --- | --- |
| Context | The system and its neighbours (users, external systems) | Everyone, including non-technical |
| Container | Deployable/runnable units: apps, services, stores | Developers, operators |
| Component | Modules inside a container and their interactions | Developers working in it |
| Code | Classes and functions | Rarely worth hand-drawing; generate it |

Draw one level deeper than the question asks. Every arrow states what travels and over which
protocol. Date the diagram and list what it omits.

## The document, minimal but real

```
1. Purpose and scope          — what this system is for, and what it is not
2. Stakeholders and concerns  — who cares about what
3. Context                    — C4 level 1, external interfaces
4. Solution strategy          — 5–10 sentences: the shape and why
5. Building blocks            — table: name | responsibility | owner of data | interfaces
6. Runtime scenarios          — 2–3 sequences, one of them a failure path
7. Deployment                 — where it runs, what it depends on
8. Quality scenarios          — the 2–3 that drive the structure, with numbers
9. Decisions                  — links to ADRs
10. Risks and debt            — what is known to be wrong
```

## Keeping it alive

- Store it next to the code, in Markdown, and update it in the same commit as the change it
describes.
- A section that has not been touched in a year is either stable (say so) or wrong (delete
  it). Stale confidence is worse than absence.
- Prefer fewer, denser views over a complete set nobody reads.

## Checklist

- [ ] Stakeholders and their concerns are listed, and each concern maps to a view.
- [ ] Context is drawn before anything internal.
- [ ] Building blocks name a responsibility and a data owner each.
- [ ] At least one runtime scenario shows a failure path.
- [ ] Quality scenarios carry numbers.
- [ ] Decisions point at ADRs; risks and debt are named.
- [ ] The document says what it deliberately leaves out.
