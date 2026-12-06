# The checklist, by axis

Ordered by cost of the defect, not by ease of spotting. Stop at the first blocking item.

## 1. Design and fit

- [ ] Does this belong in this codebase, this module, this layer?
- [ ] Does it integrate with the existing patterns or invent a dialect?
- [ ] Is the abstraction earned (second implementation or real test double)?
- [ ] Is it over-engineered: extension points, config knobs or generality for a future nobody
      ordered?
- [ ] Is now the right time — does it conflict with work in flight?

## 2. Functionality

- [ ] Does it do what the change says, and nothing else?
- [ ] Are the failure paths handled: empty, missing, duplicate, timeout, partial failure,
      concurrent access?
- [ ] Is behaviour at the boundaries right: zero, one, max, null/undefined, unicode, timezone?
- [ ] Are errors visible and typed, or swallowed and logged into the void?
- [ ] Is anything irreversible happening (delete, migration, external call with side effects)?

## 3. Security and data

- [ ] Authorisation checked per object on the server, not per session?
- [ ] Input validated at the boundary, encoded at the sink (SQL, shell, HTML, URL)?
- [ ] Secrets absent from code, tests, fixtures, logs and error messages?
- [ ] Personal data handled: minimised, retained only as needed, not logged?
- [ ] Dependencies added or bumped: known advisories checked?

## 4. Complexity

- [ ] Longest function describable without "and"?
- [ ] Nesting flatter than three levels?
- [ ] Duplicated knowledge (not duplicated text) removed or justified?
- [ ] Names carry meaning at the call site, without opening the callee?
- [ ] Comments explain *why*, and none of them restates the code?

## 5. Tests

- [ ] Tests present, in the same change as the code?
- [ ] Do they assert behaviour rather than implementation details?
- [ ] Would each test fail if the code were wrong? (Read the assertion, not the name.)
- [ ] Are the important boundaries covered, or only the happy path?
- [ ] Any sleep, shared state or network dependency that makes them flaky?

## 6. Debris and hygiene

- [ ] No dead code, unused exports/params, commented-out blocks, debug prints?
- [ ] No `TODO` without an owner and a condition?
- [ ] Formatter and linter clean; no wholesale reformat hidden in a logic change?
- [ ] Docs that would now mislead updated (README, ADR, runbook, `--help`)?

## 7. Operability

- [ ] Migrations forward-only, reversible in data terms, tested on a copy?
- [ ] Logs carry what an operator needs, without secrets?
- [ ] A new failure mode has a signal (log line, metric, alert) someone will see?
- [ ] Config added to the environment rather than hard-coded?

## The two questions that catch most of it

1. **"What happens when this is called twice?"** — duplicates, retries, replays.
2. **"What happens when the thing it depends on is down or slow?"** — every external call.

If the diff does not answer both, that is the review comment.
