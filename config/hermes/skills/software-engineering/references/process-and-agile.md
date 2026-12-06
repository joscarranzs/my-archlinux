# Process, agile and models

SWEBOK v4 KA10 (Process) and KA11 (Models and Methods). A process is a hypothesis about how
work flows; the only test is whether it makes delivery faster and safer for the people
doing it.

## What the Agile Manifesto actually says

Four values (agilemanifesto.org), stated as preferences, not absolutes:

1. Individuals and interactions over processes and tools.
2. Working software over comprehensive documentation.
3. Customer collaboration over contract negotiation.
4. Responding to change over following a plan.

The twelve principles behind it are the operational content; the ones with teeth for
engineering work:

- Highest priority: satisfy the customer through **early and continuous delivery** of
  valuable software.
- **Welcome changing requirements**, even late — change is advantage, not failure.
- Deliver working software **frequently**, in weeks rather than months, preferring shorter
  timescales.
- Working software is the primary measure of progress.
- **Sustainable pace**: the team should be able to keep it indefinitely.
- **Technical excellence and good design enhance agility** — the principle people skip and
then wonder why velocity collapsed.
- **Simplicity**: maximising the work not done is the art.
- **Self-organising teams** and **regular reflection** on how to become more effective.

Read that way, Agile is not a ceremony list; it is an argument for small batches, honest
feedback and not lying about progress.

## The frameworks, sized

| Framework | Core mechanism | Fits | Breaks when |
| --- | --- | --- | --- |
| **Scrum** | Fixed-length sprints, three roles, five events, ordered backlog | Small team with a product owner and real stakeholders | Ceremonies run as liturgy; no one owns the backlog |
| **Kanban** | Visualise flow, limit WIP, measure cycle time | Continuous work, support, ops, solo with a queue | Cards pile up because WIP is not enforced |
| **XP** | Engineering practices: TDD, pair programming, continuous integration, small releases, refactoring | Teams whose bottleneck is code quality | Practices adopted without the whole set, so none of them pay off |

For a solo author, the honest answer is usually: **Kanban with a WIP limit of 1-2 plus a
weekly reflection**, no sprints, no story points, no standups. Adopt a framework only when
the pain it solves actually exists.

## Artefacts that carry their weight

- **Backlog**: one ordered list, small at the top, coarse at the bottom.
- **Definition of Done**: the shared bar for "finished" (`construction-and-quality.md`).
- **Retrospective**: what helped, what hurt, one change for next cycle. A retro with five
  actions and no owners is a meeting, not a process.
- **Definition of Ready**: the minimum for an item to be startable (role, outcome,
  acceptance criterion). Optional, but cheap.

## Process metrics that do not corrupt behaviour

Prefer flow measures over individual productivity measures: cycle time, throughput, WIP,
lead time, escaped defects, change failure rate. The SPACE framework (Forsgren et al.)
makes the point explicit: satisfaction, performance, activity, communication and efficiency
are separate dimensions, and any single metric used to judge people will be gamed. Measure
the system, not the person.

## Models and methods (KA11), by usefulness

- **Incremental + iterative** is the default and the only one that scales down to one
  person: small increments, each verified.
- **Waterfall** fits when requirements are genuinely fixed by contract and change is
  expensive by nature (regulated hardware, fixed-bid delivery). It fails when requirements
  could have been learned earlier.
- **Spiral / risk-driven** (Boehm): each cycle starts with the biggest risk — the ancestor of
  "test the riskiest assumption first".
- **Prototyping / spikes**: timeboxed learning that gets deleted; promotes the knowledge, not
  the code.
- **DevOps**: the same discipline as delivery with the wall removed — whoever writes it ships
  it and operates it (`delivery-and-operations.md`).

## Teams and structure

- **Conway's law**: the system mirrors the communication structure that produced it. If the
  architecture feels wrong, look at who talks to whom.
- **Team Topologies** (Skelton, Pais): stream-aligned teams own a flow of value; platform
  teams reduce cognitive load; the point of a platform is self-service, not gatekeeping.
- **Cognitive load is a real budget.** A service nobody can hold in their head will be
  operated by nobody.

## Anti-patterns

| Anti-pattern | Smell |
| --- | --- |
| Cargo-cult agile | Ceremonies complete, delivery unchanged |
| Velocity as a target | Story points inflate, quality falls |
| Long-lived feature branches | Merge pain, integration surprises |
| Quality gate as a separate team | Thrown over the wall, nobody owns defects |
| Estimation as commitment | Sandbagging and pressure to under-report |
| Hero culture | Bus factor of one, no runbooks, no rotation |

## Checklist

- [ ] Does each ritual have a named pain it removes?
- [ ] Is there one ordered backlog and one definition of done?
- [ ] Is WIP limited so work finishes instead of starting?
- [ ] Do the metrics describe the flow, not the people?
- [ ] Is the chosen method the smallest one that fits the project?
- [ ] Did the last retrospective produce one change that actually happened?
