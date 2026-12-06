# Architecture and design

SWEBOK v4 KA2 (Architecture) and KA3 (Design). Architecture is the set of decisions that
are expensive to reverse: boundaries, dependencies, data ownership, interaction styles.
Design is everything below that. Both exist to make change cheap, not to look impressive
in a diagram.

## The questions architecture must answer

1. **What are the parts** and what does each own (state, rules, data)?
2. **Which direction do dependencies point**, and what happens when one part is down?
3. **Where does data live and who may write it?** One writer per fact.
4. **How does a request travel** from user to storage and back, including failure paths?
5. **What is deliberately not built** (the non-goals), so nobody assumes it.

## Documenting it: C4, at the level you need

The C4 model (Simon Brown) gives four zooms — **Context** (system and its neighbours),
**Container** (deployable units: process, database, service), **Component** (modules inside
a container), **Code** (classes, usually generated, rarely hand-drawn). It is notation
independent: boxes and arrows are fine.

Rules that keep diagrams useful:

- Draw **one level deeper than the question asks**, never all four by default.
- Every arrow: what travels, in which direction, over which protocol.
- Date the diagram and say what it deliberately omits. An undated diagram is a lie with
  good typography.
- Prefer a diagram that fits on one screen over a complete one nobody reads.

## Recording decisions: ADRs

Michael Nygard's Architecture Decision Record (2011) is the cheapest durable artefact in
software engineering: one short file per architecturally significant decision, kept in the
repo, numbered sequentially, never deleted.

```markdown
# ADR 7: Queue the webhook deliveries instead of calling inline

## Status

Accepted (2026-12-05). Supersedes ADR 3.

## Context

Provider retries for 24h and rate-limits at 10 rps; the current inline call blocks the
request and drops events when the provider is slow. Facts only, no opinions here.

## Decision

Writes go to a durable queue; a worker delivers with exponential backoff. We will accept
at-most-once delivery from the queue in exchange for bounded request latency.

## Consequences

Easier: provider slowness no longer affects request latency; retries are observable.
Harder: two processes to deploy, a queue to operate, and duplicates are now possible and
must be handled by the consumer.
```

- Status is one of proposed / accepted / deprecated / superseded (with a link).
- Consequences list the **negative** ones too; a decision with no cost was not a decision.
- Write it when the decision is made, not after the fact; an ADR reconstructed from memory
documents the rationalisation, not the reasoning.

## Design principles worth applying

- **Cohesion up, coupling down.** A module should have one reason to change and few
  reasons to know about the rest of the world. ISO/IEC 25010:2023 calls the result
  modularity: a change in one component should not leak into others.
- **Depend on abstractions at boundaries you own**, not on every class. An interface with
  one implementation and no test double is a layer tax.
- **Push decisions to the last responsible moment**: choose a database when the data model
  is known, not before. Reversibility beats foresight.
- **Design for deletability.** The best module is one you can remove without a migration.
- **Conway's law is real**: the system will mirror the communication structure of whoever
  builds it. For a solo author, that means the architecture should mirror *his* attention
  span — few moving parts, obvious ownership.
- **Solve the problem you have.** Over-engineering is a reviewable defect (Google's review
guide calls it out explicitly): generic frameworks for one caller, extension points for
future users who never arrive.

## Choosing a shape

| Shape | Good when | Cost |
| --- | --- | --- |
| Single process, clear modules | Default. One deploy, one debugger, one log | Needs internal discipline instead of network boundaries |
| Client + server | Shared data, multiple clients | Two deploy paths, versioning between them |
| Service(s) | Independent scaling or independent failure domains, real team boundaries | Distributed failures, tracing, eventual consistency |
| Event-driven | Work that must survive restarts or fan out | Ordering, duplicates, observability burden |

Default to the smallest shape that fits. Migrating later is a known path (strangler);
starting distributed because it might grow is a debt taken with no repayment plan.

## Models and methods (KA11), used sparingly

- **UML**: use two or three diagrams (sequence for one flow, class for one aggregate),
  not the language. An out-of-date UML set is worse than a sketch.
- **Domain-Driven Design** (Evans): invest in a shared language — one word per concept, in
  code and conversation — before investing in aggregates and bounded contexts.
- **Design patterns** (GoF): they name solutions, they are not goals. If a pattern name is
  the justification for a structure, the justification is missing.
- **Prototype then delete**: spikes answer questions; promote only the understanding, not
  the code.

## Checklist

- [ ] Every boundary has an owner and one writer per fact.
- [ ] Dependency direction is stated and respected by imports.
- [ ] Irreversible decisions have an ADR with negative consequences listed.
- [ ] The diagram answers the question asked, is dated and says what it omits.
- [ ] Nothing exists only for a hypothetical future user.
- [ ] A new contributor can tell where a change belongs without asking.
