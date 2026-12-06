# Boundaries and styles

Boundaries are the expensive part of architecture: once code lives on one side of a line and
data on the other, moving them is a project. Spend the effort there and keep everything else
cheap.

## Finding the boundaries

- **By data ownership.** Each fact has exactly one writer. If two places write the same fact,
  that is the boundary, not a detail.
- **By rate of change.** Things that change together live together; things that change for
  different reasons get a line between them.
- **By failure domain.** What must keep working when this part dies? That answer is a
  boundary.
- **By team and attention.** Conway's law is not optional: the system mirrors the
  communication structure. For a solo author, the constraint is attention span — few moving
  parts, obvious ownership, one debugger.
- **By trust.** Anything crossing from less-trusted to more-trusted input has a validation
  boundary, and it belongs where the trust changes.

Test of a good boundary: you can describe it in one sentence, and deleting the module does not
require a data migration.

## Cohesion and coupling, operationally

- **High cohesion**: a module's contents change for one reason. If a module needs the word
  "and" to describe it, it is two modules.
- **Low coupling**: few reasons for a module to know about the rest of the world. Count the
  imports; each one is a reason the module can break for someone else's sake.
- **Stable dependencies**: depend on things that change less often than you do. Domain rules
  are the most stable thing in the system; put them at the bottom of the dependency graph.

## Styles, honestly compared

| Style | Strength | Cost | Choose when |
| --- | --- | --- | --- |
| Modular monolith | One deploy, one log, one debugger; refactor is cheap | Needs internal discipline; a bad module boundary is invisible | Default for solo and small teams |
| Layered | Familiar, easy to onboard | Layers leak; "service" becomes a dumping ground | Convention-driven stacks, small scope |
| Hexagonal / ports and adapters | Domain isolated from I/O; testable core | More indirection for simple CRUD | Logic worth testing, multiple I/O paths |
| Event-driven | Survives restarts, fans out, decouples producers | Ordering, duplicates, eventual consistency, tracing burden | Work that must outlive a request, or true fan-out |
| Microservices | Independent deploy and failure domains | Distributed failures, network, versioning, operational load | Multiple teams needing independent release cadence |
| Serverless | No idle cost, no servers to run | Cold starts, vendor limits, local testing pain | Spiky or event-driven workloads |
| Client-server / BFF | Shared data, several clients | Two deploy paths, version skew | Multiple front ends over one domain |

Decision rule: choose the **smallest** style that satisfies the quality scenarios, and write
down which quality made you go bigger. Migrating from monolith to services along a seam is a
known path (strangler); starting distributed without a driver is debt with no repayment plan.

## Communication contracts

For each interaction, specify:

- direction and initiator (request/response, push, batch)
- the payload contract and its versioning rule
- failure behaviour: timeout, retry with backoff, idempotency key, dead letter, user-visible
  degradation
- the trust boundary: what is validated where, and what is assumed afterwards

In-process calls do not need a network contract, but they do need the same clarity about
failure: an exception policy, not an accident.

## Technology choices, made defensible

Record, for each significant technology: the constraint it satisfies (licence, team skill,
operational cost, ecosystem, regulation), the alternative rejected, and the exit cost. A
choice with no rejected alternative is fashion; a choice with no exit cost is rare enough to
be worth noting.

## Documentation of structure, minimum

- One diagram per level you actually use (context, container).
- A table: block | responsibility | owns data | talks to | failure mode.
- ADRs for the boundaries and the technologies.
- A short "rules" section: dependency direction, where validation happens, how errors
  propagate, what is forbidden.

## Checklist

- [ ] Every fact has exactly one writer.
- [ ] Dependency direction is stated and enforced by imports.
- [ ] Each boundary can be described in one sentence.
- [ ] The chosen style is the smallest that meets the quality scenarios, and the rejected ones
      are named.
- [ ] Every interaction specifies failure behaviour, not just the happy path.
- [ ] Technology choices name the constraint and the exit cost.
