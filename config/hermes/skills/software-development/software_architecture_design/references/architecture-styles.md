# Architecture styles and how to choose

Decision guide grounded in Fowler's writing on monolith-first and the microservice premium, Cockburn's Hexagonal Architecture (ports and adapters), and the event pattern vocabulary from Fowler's 2017 note.

## Forces checklist

Fill this before naming a style. Each driver should be concrete enough to argue about.

| Force | Question | Signal for more structure |
| --- | --- | --- |
| Team size and topology | How many teams deploy what, and how often? | Multiple teams blocked on one release |
| Deployment boundary | Must parts ship on different schedules or runtimes? | Independent release cadence or regulatory isolation |
| Consistency | Is strong transactional consistency required across operations? | Money, inventory, bookings |
| Scale | Which hotspots need independent scaling? | One path dominates load |
| Domain volatility | Which areas change weekly vs yearly? | Frequent rule changes in one area |
| Integration surfaces | How many UIs, partners, batch jobs, CLIs drive the same logic? | Several entry points over one workflow |
| Ops maturity | CI/CD, observability, on-call, tracing in place? | Any distributed style multiplies this cost |

## Style comparison

| Style | What it is | Choose when | Main costs |
| --- | --- | --- | --- |
| Modular monolith | One deployable, modules with explicit interfaces and owned data | Default for new systems; small or medium teams; boundaries still unknown | Discipline needed to keep modules apart; extraction later is work |
| Layered | Horizontal layers (presentation, application, domain, infrastructure) | Legacy codebases or simple CRUD where layers already exist | Layer leakage; business logic drifting into controllers |
| Hexagonal (ports and adapters) | Application core exposes ports; adapters plug in UI, DB, messaging | Business logic must run without UI or database; multiple inputs; heavy domain rules | Mapping between domain and external models; more interfaces |
| Event-driven | Components communicate through events (notification, state transfer, sourcing, CQRS) | Independent side effects; audit trails; decoupled integrations; acceptable eventual consistency | Harder debugging and flow visibility; eventual consistency; operational tooling |
| Microservices | Independently deployable services around business capabilities | System too complex for one monolith; many teams; independent scaling or release | Deployment, monitoring, network and data consistency overhead (the premium) |

Layered and hexagonal are not opposites: a hexagon usually has layers inside its core. Microservices and modular monolith are deployment choices, and either can be hexagonal inside.

## Decision path

1. Start with a modular monolith unless forces prove otherwise. Successful microservice stories mostly start from a monolith that grew; greenfield microservice systems often end in trouble. Good modularity is what makes later extraction possible.
2. Inside it, shape the core with ports and adapters whenever logic must be testable without I/O or is driven from more than one interface.
3. Add events only when a side effect is independent of the caller or several consumers need the same fact; pick the event pattern deliberately.
4. Consider splitting into services when team autonomy, independent deploy or scale is actually blocked, and the boundaries have been stable in production.

## Event-driven patterns

| Pattern | What travels | Coupling | Watch out |
| --- | --- | --- | --- |
| Event notification | Minimal ids plus a link back to the source | Low | Hidden flows; an event used as a passive-aggressive command |
| Event-carried state transfer | Event carries the changed data | Low at runtime, data duplication at rest | Receiver must maintain its copy |
| Event sourcing | The event log is the source of truth; state is derived | Owned by one context | Replays with external side effects; needs snapshots |
| CQRS | Separate write and read models | Read model is eventually consistent | Only worth it where read/write shapes really differ |

## Context map patterns

Use these to label relationships between modules and contexts.

| Pattern | Meaning |
| --- | --- |
| Anticorruption layer | Downstream translates the upstream model into its own; upstream stays untouched |
| Conformist | Downstream adopts the upstream model as-is to avoid translation |
| Open-host service | Upstream exposes a stable published protocol for many consumers |
| Shared kernel | Two teams share a small, explicitly co-owned model |
| Partnership | Two teams coordinate releases and changes jointly |
| Customer/supplier | Upstream plans for downstream needs; downstream depends on upstream roadmap |
| Published language | A documented shared interchange language for integration |
| Separate ways | No integration; duplicate the concept |

## Hexagonal in one paragraph

Application core talks to the outside only through ports. Adapters convert technology-specific calls into port calls and back. Inside should not know whether it is driven by a test, a CLI, a queue or a GUI, and swapping the database to a file or an in-memory fake should not change the core. Dependency inversion makes infrastructure depend on the core, never the reverse.

## Sources

- Monolith First: https://martinfowler.com/bliki/MonolithFirst.html
- Microservice Premium: https://martinfowler.com/bliki/MicroservicePremium.html
- Hexagonal Architecture (2005): https://alistair.cockburn.us/hexagonal-architecture/
- What do you mean by Event-Driven: https://martinfowler.com/articles/201701-event-driven.html
- Bounded Context: https://martinfowler.com/bliki/BoundedContext.html
- Context Mapping patterns: https://github.com/ddd-crew/context-mapping
