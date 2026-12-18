---
name: software_architecture_design
description: Use when choosing an architecture style or writing ADRs.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Architecture, ADR, Hexagonal, Events]
    related_skills: [github_repo_architecture_mapping, code_refactoring]
---

# Software architecture design

Chooses an architectural style from concrete forces (modular monolith, layered, hexagonal or event-driven), isolates business logic from infrastructure, and records each significant decision as an ADR with its benefits and costs. Contracts, dependency-direction enforcement and error rules live in `domain_boundaries_and_contracts`.

## When to Use

- "which architecture should we use", "monolith or microservices", "hexagonal vs layered"
- Starting a greenfield service or untangling business logic from framework code.
- Recording an architecture decision so the team and future hires can see why.

Don't use for: module contracts, dependency linting or error taxonomy (`domain_boundaries_and_contracts`); mapping modules of an existing repo (`github_repo_architecture_mapping`).

## Prerequisites

None to decide and document. Enforcement tools per stack are optional here; the sibling skill configures ArchUnit, dependency-cruiser or import-linter.

## How to Run

Copy `templates/adr.md` to `docs/adr/NNNN-title.md` per decision, then check the decision log:

```
python3 scripts/adr_lint.py docs/adr
```

## Quick Reference

| Topic | Covers | File |
| --- | --- | --- |
| Style selection | forces, monolithic default, layered, hexagonal, event patterns, microservice criteria | `references/architecture-styles.md` |
| Logic isolation | ports and adapters, dependency rule, package layout, fakes | `references/isolation-and-adapters.md` |
| ADR practice | Nygard format, statuses, superseding, when to write one | `references/adr-practice.md` |
| ADR template | copy per decision | `templates/adr.md` |
| ADR lint | numbering, required sections, status, costs listed | `scripts/adr_lint.py` |

## Procedure

1. Write the forces down: team size and skills, deployment boundaries, consistency requirements, traffic and scale, domain volatility, operational maturity. Done when each driver is measurable rather than a preference.
2. Pick the simplest style that fits the forces. Default to a modular monolith; use layered only as its internal shape, hexagonal when business logic must be testable without UI or database or there are several external interfaces, and events when side effects are independent and eventual consistency is acceptable. Table and decision path in `references/architecture-styles.md`.
3. Draw the module map from business capabilities and mark each relationship with a context-map pattern (anticorruption layer, conformist, open-host service, shared kernel, partnership). Done when every arrow has a direction and a pattern.
4. Isolate business logic: domain code has no framework, ORM, HTTP or SDK imports; use cases depend on ports; adapters implement ports and translate data and errors at the edge. Layout in `references/isolation-and-adapters.md`.
5. Record each significant decision as one ADR: short noun-phrase title, context of forces, decision in active voice ("We will..."), status, and consequences including negative ones. One to two pages, numbered sequentially, never deleted. Rules in `references/adr-practice.md`.
6. State the costs out loud: operational overhead, team learning curve, distributed complexity, test maintenance, migration effort. Done when an ADR names at least one real negative consequence.
7. Run `scripts/adr_lint.py docs/adr` and fix numbering, status or missing sections before sharing the decision log.

## Pitfalls

- Microservices carry a premium in deployment, monitoring and eventual consistency; don't start there unless the system is too complex to manage as a monolith.
- Layered diagrams lie when arrows point outward; source dependencies point toward the domain, and infrastructure depends on the domain.
- A hexagon that passes ORM entities around as its domain model is not isolated; adapters must map to domain types.
- Event notification chains hide the flow from the code; if a business process spans events, make the process explicit.
- Event sourcing is unrelated to being asynchronous and does not require every consumer to read the log; keep it apart from notification and state transfer.
- An ADR that lists only positive consequences is advocacy, not a record.
- Never edit an accepted ADR to hide a reversal; mark it superseded and link the new one.
- Copying a reference architecture without its forces usually imports costs nobody asked for.

## Verification

`scripts/adr_lint.py docs/adr` exits 0, the module map names a pattern per relationship, and a quick import check on the domain package finds no framework or infrastructure libraries.
