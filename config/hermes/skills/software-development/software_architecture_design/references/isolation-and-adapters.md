# Isolating business logic with ports and adapters

How to keep domain and use-case code free of frameworks, databases and transport details. Grounded in Cockburn's Hexagonal Architecture and the dependency-inversion principle.

## The rule

Source dependencies point inward toward the domain. Domain and application code never import HTTP routers, ORM models, queue clients, SDKs, UI frameworks or config libraries. Infrastructure code imports the core and implements interfaces the core declares.

| Layer | Contains | May import | Never imports |
| --- | --- | --- | --- |
| Domain | Entities, value objects, domain services, domain events, rules | Language stdlib and domain-only helpers | ORM, HTTP, queues, SDKs, DI containers |
| Application | Use cases, commands/queries, port interfaces, transaction boundary | Domain | Concrete adapters, framework decorators |
| Inbound adapters | HTTP handlers, CLI, consumers, schedulers | Application, transport libraries | Domain internals directly |
| Outbound adapters | Repositories, gateways, email/payment/SMS clients | Application ports, domain types, drivers | Use cases or inbound adapters |
| Composition root | Wires adapters to ports, config, lifecycle | Everything | Business rules |

## Ports

- A port is an interface owned by the core and named in domain language: `OrderRepository`, `PaymentGateway`, `Clock`, `Notifier`.
- Driving ports (inbound) are the use cases the outside calls; driven ports (outbound) are what the core needs from the outside.
- Keep ports narrow and task-focused. A port with twenty methods is a sign the boundary follows a library, not the domain.
- Use domain types on both sides of the port. Define DTOs only at the process boundary (HTTP payloads, messages), not in the core.

## Adapters

- An adapter converts one technology to one port. Each adapter owns its own mapping functions between wire/DB records and domain objects.
- Map in both directions; never let an ORM entity or generated client struct escape into the application layer.
- Translate errors inside the adapter: SQL errors, timeouts and 5xx responses become the port's declared error types (see `domain_boundaries_and_contracts` for the taxonomy).
- Fakes for tests live next to the port as in-memory adapters; they must behave like the real adapter for errors and not-found cases too.
- One port can have several adapters: SQL, in-memory, file, HTTP. Adding a CLI or batch job then costs an inbound adapter, not a rewrite.

## Layout sketch

```
src/
  domain/          entities, value objects, rules        (no deps)
  application/     use cases, ports                      (depends on domain)
  adapters/
    inbound/http/  controllers, presenters
    outbound/db/   repositories, migrations
    outbound/pay/  payment client
  bootstrap/       composition root, DI wiring, config
```

Package by feature inside each ring when the codebase is large: `modules/orders/{domain,application,adapters}` rather than one global `domain/` for everything.

## Use case shape

1. Load what is needed through ports.
2. Enforce a domain rule; raise a domain error when violated.
3. Persist through ports inside one transaction boundary owned by the use case.
4. Return a domain result or DTO, never an HTTP response.

A use case signature like `placeOrder(cmd): Promise<Result<OrderId, PlaceOrderError>>` is independent of Express, FastAPI or Lambda.

## Testing consequences

- Domain unit tests: pure, fast, no I/O.
- Use-case tests: drive the use case with in-memory fakes for driven ports; assert domain state and emitted events.
- Adapter contract tests: each adapter must satisfy the same port test suite against a real engine (containerised DB) where practical.
- End-to-end tests: one or two happy paths per entry point; the pyramid stays usable because logic sits inside.

## Smells that the isolation is fake

| Smell | What it means |
| --- | --- |
| Domain entity inherits ORM base class or has lazy-loaded relations | ORM owns the model |
| Use case imports framework request or response objects | Transport leaked in |
| Port named after a library (`StripeClient`) | Boundary follows vendor, not need |
| Business rules inside controllers or SQL triggers only | Logic outside the core |
| Domain module depends on config or env vars | Infrastructure concern inside |
| Transactions span several adapters with no owner | Boundary and transaction unclear |

## Checklist

1. Does the domain package compile with zero third-party imports?
2. Are all external calls expressed as ports owned by application code?
3. Do adapters translate both data and errors?
4. Can the main use cases run in tests using in-memory adapters?
5. Is there exactly one composition root wiring real adapters?

## Sources

- Hexagonal Architecture (2005): https://alistair.cockburn.us/hexagonal-architecture/
- Bounded Context: https://martinfowler.com/bliki/BoundedContext.html
