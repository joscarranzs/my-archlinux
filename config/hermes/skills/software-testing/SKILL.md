---
name: software-testing
description: "Use when deciding what to test and how to prove it."
version: 1.0.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [testing, quality, verification, validation, test-design, istqb, acceptance]
    category: software-development
    related_skills: [clean-code, code-review, security-tests, project-engineering]
---

# Software testing

Testing answers two different questions, and conflating them is the source of most test
strategies that fail:

- **Verification** — did we build the thing right (does it match the spec, the rules, the
  boundaries)?
- **Validation** — did we build the right thing (does it solve the user's problem)?

A suite can be green and the product useless. Both questions need an answer, and they need
different activities: automated tests for verification, acceptance against real expectations for
validation.

The failure mode is a large suite nobody trusts: slow, flaky, tied to implementation, deleted
the first time it blocks a release.

## When to Use

- Deciding what to test, at which level, and what to skip deliberately.
- A test suite that is slow, flaky or ignored.
- Before a release, to decide whether the evidence is sufficient.
- When a bug escaped, to add the test that would have caught it.

## Strategy in five decisions

1. **Levels**: component (unit), integration, system, acceptance — ISTQB's four levels, each
   with its own objective and basis. Pick the level where the risk lives.
2. **Types**: functional (what it does), non-functional (how well: performance, security,
   usability, reliability), structural/white-box (coverage of the implementation).
3. **Distribution**: many small tests, few broad ones. The pyramid, not the ice-cream cone.
4. **Risk**: test in proportion to consequence. Money, auth and data loss first; formatting last.
5. **Evidence**: an exit criterion, written before the run — what must pass for "tested" to mean
   something.

ISTQB's levels and ISO/IEC/IEEE 29119's process model (organisational, management and dynamic
test processes, with the documentation as their output) are the reference frames; neither
requires filling in every artefact for a small project.

## Route

| Question | Reference |
| --- | --- |
| Levels, types, risk-based strategy, exit criteria | `references/strategy.md` |
| How to derive cases from a requirement | `references/design-techniques.md` |
| Automation, pyramid, flakiness, CI, test data | `references/automation.md` |
| Verification vs validation, UAT, release gate | `references/acceptance.md` |
| Where these claims come from | `references/sources.md` |

Related: code-level rules in `clean-code`; review of tests in `code-review`; vulnerabilities in
`security-tests`.

## Rules

- **Test what you cannot re-derive by reading**: business rules, boundaries, error paths, bugs
  already fixed. Getters and framework behaviour are noise, not tests.
- **A test that cannot fail is not a test.** Read the assertion, imagine a wrong implementation,
  check it would go red.
- **Test the contract, not the implementation.** Private calls, log strings and internal ordering
  are not behaviour.
- **Deterministic or deleted.** Time, network, ordering and shared state are the four sources of
  flakes; a flaky test is a defect in the suite.
- **Fast locally, red in CI within minutes.** If it does not run in seconds on the dev machine,
  it will be skipped.
- **Coverage is a map, not a target.** It shows untested risk; optimising the number produces
  tests that execute code and assert nothing.
- **Every escaped bug earns a regression test**, named after the bug.
- **Quality attributes are tested too**: latency, availability, security and usability each need
  a check or an explicit acceptance of the risk.

## Anti-patterns

| Symptom | Real problem |
| --- | --- |
| Mostly end-to-end tests (ice-cream cone) | Slow, flaky suite; trust collapses |
| Tests asserting log strings and private calls | Coupled to implementation; break on refactor |
| "100% coverage" with no assertions | Metrics replacing reasoning |
| Same scenario duplicated at three levels | Maintenance cost with no extra confidence |
| `sleep(2)` in a test | A slow flake with a countdown |
| No exit criteria | "Tested" means whatever the loudest person says |
| Testing only the happy path | The failure paths are where the money is |

## Checklist

- [ ] Levels chosen per risk; distribution looks like a pyramid.
- [ ] Business rules, boundaries and error paths are covered.
- [ ] Every known bug is pinned by a regression test.
- [ ] Assertions are on behaviour and would fail on a plausible wrong implementation.
- [ ] No sleeps, shared state or live network in the default suite.
- [ ] Exit criteria written before running the tests.
- [ ] Non-functional requirements have a check or an accepted risk.
