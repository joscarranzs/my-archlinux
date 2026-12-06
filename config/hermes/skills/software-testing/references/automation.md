# Automation

Automation is a feedback loop, not a quality guarantee. Its value is the **cost of the bug you
did not ship** minus the **cost of maintaining the test**.

## The pyramid, in practice

Mike Cohn's metaphor, popularised by Fowler and Vocke: **many unit tests, some integration
tests, very few end-to-end tests.** The inverted shape — mostly E2E — is the ice-cream cone:
slow, brittle and eventually ignored.

| Level | Scope | Speed | Use for |
| --- | --- | --- | --- |
| Unit | One function/class, collaborators replaced | ms | Rules, edge cases, calculations |
| Integration (narrow) | One boundary: DB, HTTP handler, queue, filesystem | tens–hundreds of ms | Serialisation, queries, contracts |
| End-to-end | The whole system via UI/API | seconds–minutes | Two or three critical journeys |

Two rules from the canonical article:

1. If a high-level test catches a bug, **write the lower-level test** that would have caught it.
2. **Push tests down** — a high-level test should cover only what lower levels cannot.

## Doubles, minimal

Stub what you do not own (payment API, clock, network); use the real thing for what you own when
it is cheap (local database, temp filesystem). If every unit test needs five mocks, the units are
too coupled — fix the seam (`clean-code`), not the test.

## Determinism

The four sources of flakiness: **time**, **network**, **order**, **shared state**.

- Inject a clock; never read the wall clock in logic under test.
- No live network in the default suite; contract tests against a fake or a dedicated instance.
- Tests must pass in any order, in parallel, and twice in a row.
- Generate unique fixture data (ids, emails, ports) instead of truncating shared tables.

A flaky test is a defect, not noise: quarantine it out of the gate and fix or delete it within
days. "Rerun until green" destroys the suite's credibility permanently.

## CI

- One command locally, identical in CI. Anything else is two systems to debug.
- Red within minutes of a break, with a message that says which assertion failed.
- Fail fast, but never flaky-as-blocking without a quarantine path.
- Test the artefact that ships: same lockfile, same build.

## Test data

- Build data in the test, not from a shared mutable fixture. Fixtures rot and couple tests.
- Need realism at scale? Generate it; do not copy production data (privacy and volume problems).
- Clean up in a way that survives a failing test (transaction rollback or scoped namespace).

## Coverage

Use it as a **map of risk**: "this module has 0%" is a finding; "we are at 79%" is not.
Optimising the number produces assertion-free tests. Where failure is expensive or regulated,
raise the bar; elsewhere, deliberate documented gaps beat 100% of `assert true`.

## Metrics that help

- Defects found per level (where do your bugs actually live?).
- Escaped defects, and the test that would have caught each.
- Suite duration (a suite over a few minutes gets skipped).
- Flake rate per test, tracked, with an owner.

## Checklist

- [ ] Distribution is pyramid-shaped; E2E limited to critical journeys.
- [ ] No wall clock, live network, order dependence or shared mutable fixtures.
- [ ] One command locally, same in CI, red in minutes.
- [ ] Every flake has an owner and a deadline.
- [ ] Coverage read as a risk map; gaps documented.
- [ ] Escaped defects produce a new low-level test each time.
