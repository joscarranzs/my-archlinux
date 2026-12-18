# Module boundaries and dependency direction

How to draw module borders that survive growth, and what may import what. Grounded in bounded contexts, ports and adapters, and the tooling that enforces the lines.

## What a module is

A module is a unit of ownership around one business capability or bounded context: one vocabulary, one owner, one set of data. The same word can mean different things in different modules (a "customer" in billing is not the one in support); that is a feature, not a defect.

- Each module owns its storage (tables, collections, files), its migrations and its schema.
- Other modules see only a declared public surface: exported interfaces, DTOs, published events or an API.
- Everything else is internal by convention and by lint rule.
- A module may be a folder in a monolith, a package in a monorepo or a deployable service; the boundary rules are the same, only the enforcement mechanism changes.

## Allowed edges

| From | May depend on | Example |
| --- | --- | --- |
| Domain | Nothing outside the module's domain | Entities, rules |
| Application | Domain, ports it defines | Use cases |
| Inbound adapter | Application | HTTP handler, CLI, consumer |
| Outbound adapter | Application ports, domain types | Repository, gateway |
| Composition root | Everything (wiring only) | DI setup, bootstrap |
| Any module | Another module's public surface or published events | `billing.public.InvoicePort` |

Hard rules:

- No deep imports into another module's internals.
- No cycles between modules, packages or slices.
- No shared database tables; a module that needs another's data asks its contract or keeps a local projection fed by events.
- Shared code is either a tiny domain-neutral library with an owner, or a published language (explicit DTOs and event schemas), never a grab-bag `utils`.

## Breaking a cycle

| Situation | Move |
| --- | --- |
| A needs B and B needs A for one field | Move the shared concept into a small shared kernel or published type |
| A triggers work B must do after A completes | Publish an event from A; B subscribes |
| B needs data owned by A | B keeps a local read model updated by events, or calls A's public API |
| The two "modules" share every rule | They are one module; merge them instead of faking a boundary |

## Integration styles per pair

| Style | Latency | Coupling | Choose when |
| --- | --- | --- | --- |
| Synchronous API call | Request time | Caller fails when callee fails | Caller cannot proceed without the answer |
| Event notification | Async | Low; callee knows only the fact | Side effects can happen later; ids plus minimal data |
| Event-carried state transfer | Async | Low runtime, duplicate state | Consumers must work when the source is down |
| Shared kernel | In-process | High; co-owned model | Two modules truly share one concept and one team owns it |

Never simulate integration with direct table reads or by importing another module's ORM models.

## Context-map labels

Use one label per module relationship in the map and ADR: open-host service (stable protocol for many consumers), anticorruption layer (downstream translates upstream), conformist (downstream adopts upstream model), shared kernel (co-owned model), partnership (coordinated releases), customer/supplier (upstream plans for downstream), published language (documented interchange), separate ways (no integration).

## Inside a module: package-by-feature

```
modules/billing/
  domain/            entities, value objects, rules
  application/       use cases, ports
  adapters/
    http/            inbound
    db/              outbound
  public/            exported contracts (types, interfaces, events)
  internal/          everything not in public
```

The module's public entry (`index.ts`, `public/__init__.py`, `module-info.java` exports) is its API; adding to it is a contract change.

## Data ownership

- One writer per table or collection; readers either call the owning module or keep a projection.
- Analytics and reporting use a separate read model or warehouse, never ad-hoc joins across module schemas.
- Migrations stay inside the owning module; renaming a column is internal, renaming a public DTO is a contract change.
- Cross-module transactions are an architectural signal: either the modules belong together or the flow needs a saga with explicit compensations.

## Enforcement by stack

| Stack | Tool | Mechanism |
| --- | --- | --- |
| JS/TS | dependency-cruiser | Rules on `from`/`to` paths, circular detection, `npx dependency-cruiser src` |
| Python | import-linter | `.importlinter` contracts: forbidden, protected, layers, independence, private modules, acyclic siblings; run `lint-imports` |
| JVM | ArchUnit | JUnit tests over bytecode: layered architecture, slices, free of cycles |

Run them in CI on every pull request. A rule that is documented but not executed will erode within a quarter.

## Sources

- Bounded Context: https://martinfowler.com/bliki/BoundedContext.html
- Context Mapping patterns: https://github.com/ddd-crew/context-mapping
- dependency-cruiser: https://github.com/sverweij/dependency-cruiser
- Import Linter: https://import-linter.readthedocs.io/en/stable/
- ArchUnit user guide: https://www.archunit.org/userguide/html/000_Index.html
