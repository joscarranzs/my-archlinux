# Process

A process is a hypothesis about how work flows. The only test is whether it makes delivery
faster and safer for the people doing it. Copy the ritual without the pain it removes and you
have cargo cult.

## What the Agile Manifesto actually says

Four values, stated as preferences: individuals and interactions over processes and tools;
working software over comprehensive documentation; customer collaboration over contract
negotiation; responding to change over following a plan. The twelve principles are the
operational content; the ones with teeth:

- Satisfy through **early and continuous delivery** of valuable software.
- **Welcome changing requirements**, even late — change is advantage, not failure.
- Deliver working software **frequently**, preferring shorter timescales.
- **Working software is the primary measure of progress.**
- **Sustainable pace**, indefinitely.
- **Technical excellence and good design enhance agility** — the principle everyone skips and
  then wonders why velocity collapsed.
- **Simplicity**: maximising the work not done.
- Self-organising teams; regular reflection on how to become more effective.

## Frameworks, sized

| Framework | Core mechanism | Fits | Breaks when |
| --- | --- | --- | --- |
| **Scrum** | Fixed-length sprints, three roles, five events, ordered backlog | A team with a real product owner | Ceremonies as liturgy; nobody owns the backlog |
| **Kanban** | Visualise flow, limit WIP, measure cycle time | Continuous work, support, ops, a solo queue | Cards pile up because WIP is not enforced |
| **XP** | Engineering practices: TDD, pairing, CI, small releases, refactoring | The bottleneck is code quality | Half the practices adopted, so none pay off |
| **Rolling-wave plan** | Detailed next 1–2 cycles, coarse beyond | Contractual or regulated delivery | Detail invented for month six |

For a solo author the honest answer is usually **Kanban with a WIP limit of 1–2 plus a weekly
reflection**: no sprints, no story points, no standups. Adopt more only when the pain exists.

## Flow, the measures that matter

- **Lead time** = WIP ÷ throughput (Little's law). If delivery is slow, cut work in progress
  before adding capacity.
- **Cycle time per item**, tracked as a distribution, not an average. The outliers are where
  the process hurts.
- **WIP limit**: finish before starting. Parallel work multiplies lead time and hides the
  bottleneck.
- **Planned vs unplanned work ratio**. If unplanned work dominates, the plan is fiction and
  reliability is the real project.

Never measure individuals with these. Any single metric used to judge people gets gamed.

## Artefacts worth keeping

- **One ordered backlog**, small at the top, coarse at the bottom.
- **Definition of Done**, written once and short (`project-engineering` SKILL.md).
- **Retrospective**: what helped, what hurt, **one** change with an owner for next cycle.
- **Decision log** (ADRs) for choices that will be re-litigated.

## Process anti-patterns

| Anti-pattern | Symptom |
| --- | --- |
| Cargo-cult agile | All ceremonies, no change in delivery |
| Velocity as a target | Points inflate, quality falls |
| Long-lived branches | Merge pain, late integration surprises |
| Separate quality gate | Defects thrown over a wall |
| Estimation as commitment | Sandbagging; under-reporting risk |
| Hero culture | Bus factor of one, no runbooks |

## Checklist

- [ ] Every ritual has a named pain it removes.
- [ ] One ordered backlog, one definition of done.
- [ ] WIP is limited and the bottleneck is named.
- [ ] Metrics describe the flow, not the people.
- [ ] The chosen method is the smallest that fits.
- [ ] The last retrospective produced one change that actually happened.
