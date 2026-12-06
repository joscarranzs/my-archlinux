# Testing

SWEBOK v4 KA5. A test suite is a claim about behaviour that the machine re-checks for you.
Its value is not coverage: it is **the cost of the bug you did not ship** minus the cost of
maintaining the test.

## The pyramid

The Test Pyramid (Mike Cohn, popularised by Fowler/Vocke) exists because high-level tests
are slow, brittle and expensive: write **many unit tests, some integration tests, very few
end-to-end tests**. The inverted shape — mostly E2E, few units — is the *ice-cream cone*,
and it fails in a predictable way: slow builds and a suite everybody learns to ignore.

Two rules from the canonical article:

1. If a high-level test catches a bug, **write the lower-level test that would have caught
   it**, then keep or drop the high-level one on merit.
2. **Push tests as far down as they can go.** A high-level test should cover only what the
   lower levels cannot.

What each level is for:

| Level | Scope | Speed | Use for |
| --- | --- | --- | --- |
| Unit | One function/class, collaborators replaced | ms | Rules, edge cases, calculations |
| Integration (narrow) | One boundary: DB, HTTP handler, queue, filesystem | tens-hundreds ms | Serialisation, queries, contracts with the outside |
| End-to-end | Whole system through the UI/API | seconds-minutes | Two or three critical user journeys only |

Consequence for a solo project: a handful of E2E tests on the journeys that would lose
data or money, everything else below. If the whole suite does not run in seconds locally,
it is a suite that will be skipped.

## Test what you cannot re-derive by reading

Worth testing, in priority order:

1. **Business rules** — the invariants that only exist in this program.
2. **Boundaries** — empty, one, max, null/undefined, unicode, timezone, leap day, zero
   balance, duplicate submission, out-of-order events.
3. **Error paths** — the exception that must not be swallowed, the retry that must not
   double-charge, the timeout that must degrade gracefully.
4. **Bugs already fixed** — one regression test per real bug, named after the bug.

Not worth testing: getters, framework behaviour, wiring that is checked by running the app,
and anything you would have to break the design to reach (that is a design signal, not a
test problem).

## Assertions that hold

- **One behaviour per test, one reason to fail.** A test asserting five things fails
  ambiguously and gets rewritten by the next person.
- **Test the contract, not the implementation**: assert observable output and effects, not
  private calls, log strings or internal ordering. Implementation-coupled tests break on
  refactors, and a suite that cries wolf teaches people to ignore failures.
- **Arrange / Act / Assert**, with the arrange as short as possible. A test with 40 lines
  of setup is documenting a design problem.
- **No sleeping.** Deterministic waits or a controllable clock; a `sleep` in a test is a
  slow flake with a countdown.
- **Failure messages must localise the bug**: expected vs actual, and the input that
  produced it.

## TDD (XP tradition)

Red → green → refactor: write the failing test that states the next tiny behaviour, make it
pass with the simplest code, then clean up under the passing suite. Its real product is not
the tests (they are a bonus) but **the feedback about the design**: code that is hard to
test in isolation is coupled, and the test tells you so in minutes instead of months.

Use it where the rules are subtle (parsing, pricing, state machines). Do not perform it as
a ritual for one-line delegations; test-after is legitimate when the behaviour is already
clear and the seam is obvious.

## Coverage, honestly

Coverage measures lines executed by tests, not behaviour verified. Use it as a **map of
untested risk** ("this module has 0%") and never as a target: optimising the number produces
assertion-free tests that execute code and prove nothing. Where the product is regulated or
the cost of failure is high, raise the bar; elsewhere 60-80% on the core with deliberate
gaps documented beats 100% of `assert true`.

## Flakiness is a defect

A test that fails randomly trains the team to rerun until green, which destroys the suite's
value. Treat it as a P1: non-deterministic time, network, shared state, port collisions,
ordering assumptions. Quarantine it out of the main run and fix or delete it within days —
a quarantined-forever test is dead weight with a green checkbox.

## Test doubles, minimal

Stub what you do not own (payment API, clock, network), use a real instance of what you do
own when it is cheap (local database, temp filesystem). If every unit test needs five mocks,
the units are too coupled: fix the seam first (see `architecture-and-design.md`).

## Acceptance and verification

A story is done when its acceptance criterion is checked **by a test or a recorded command**,
not by "I tried it". Put the check in the story when you write it: the criterion and its
check should be the same sentence read twice.

## Checklist

- [ ] Does the distribution look like a pyramid (many unit, few E2E)?
- [ ] Are business rules and boundaries the most covered part?
- [ ] Do tests assert behaviour, not internals?
- [ ] Is every known bug pinned by a regression test?
- [ ] Is there any `sleep`, shared state or network call that makes a test flaky?
- [ ] Does the suite run locally in seconds, and is CI red within minutes of a break?
- [ ] Is coverage used as a risk map, not a target?
