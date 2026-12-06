# Methods

Each method has a blind spot. The table is the map; the discipline is knowing which evidence you
need before choosing a tool.

## Static: SAST

Analyses source, bytecode or binaries **without executing**.

- Finds: insecure function use, unsafe data flow into sinks, hard-coded secrets, weak crypto,
  some authorisation and configuration mistakes.
- Strengths: early, repeatable, points at the exact line, no environment needed.
- Blind spots: language/framework specific, false positives, cannot prove exploitability, no
  deployment context.
- Use it: on the diff in CI (new findings fail, old ones are baselined), and in the editor.
- Tuning matters more than the tool: every language has one credible linter with security rules;
  run it strict on changed files rather than drowning in a full-repo report.

## Composition: SCA

Inventories third-party components and matches them against advisories; also licences and
provenance.

- Finds: known-vulnerable dependencies, abandoned packages, licence conflicts, out-of-date
  transitive trees.
- Strengths: high signal for real-world exploits; cheap; continuous.
- Blind spots: version ambiguity, noisy feeds, no reachability context — a vulnerability in a
  code path you never call is theoretical.
- Use it: every build, with a lockfile committed, plus an SBOM if anything ships.
- Rule: a **critical advisory with a reachable path is an incident**, not a backlog item.

## Dynamic: DAST

Tests a **running application from outside**, with requests.

- Finds: authentication and session weaknesses, missing headers, injection reachable over HTTP,
  access-control gaps, server misconfiguration, some API issues.
- Strengths: technology-independent, proves external reachability, needs no source.
- Blind spots: crawling and authentication are hard; internal paths and business logic are
  invisible; test data and workflow state strongly affect results.
- Use it: against a staging deployment that mirrors production, **authenticated**, with two or
  three roles configured so access-control checks have something to compare.
- Unauthenticated scans find the boring 20%; the interesting findings need a session.

## Instrumented: IAST

Observes the application **from inside** while tests exercise it.

- Finds: request-to-code data flows, sink usage in context, backend interactions.
- Blind spots: only executed paths; agent compatibility and performance cost.
- Use it: during integration tests, when you already have automated traffic.

## Runtime: RASP

Not a test — protection at execution. Worth knowing because it is often confused with testing: it
observes and can block behaviour in production, it does not tell you what is broken.

## Human: penetration test

A person (or a small team) attempts to achieve defined objectives against a scoped system.

- Finds: chains of small weaknesses, business-logic abuse, authorisation design flaws,
  privilege escalation — the things tools cannot chain.
- Blind spots: time-boxed, sample-based, not a code audit.
- Use it: at meaningful milestones, or before exposing something with real data.
- The output is only as good as the scope (`engagements.md`) and the threat model behind it.

## Fuzzing and property testing

Where input parsing is central (parsers, protocol handlers, file formats), generate hostile input
and assert two properties: **no crash** and **no acceptance of malformed data**. Cheap to add for
the one component that eats untrusted bytes.

## Wiring it into CI

| Stage | Gate | Fails the build on |
| --- | --- | --- |
| Commit (hook) | secret scan, formatter, lint | any secret; new lint error |
| Build | SCA, SAST on changed files | critical advisory with a reachable path; new high-severity SAST finding |
| Test | abuse tests, contract tests | any failing authorisation or injection test |
| Pre-release | DAST authenticated, dependency report | new high/critical finding |
| Periodic | full scan, pentest per milestone | tracked, not blocking |

Principle: **new code must not add findings; old findings get a baseline with an owner.**
Otherwise the gate becomes the thing people disable.

## Checklist

- [ ] Each method in use has a named blind spot the team accepts.
- [ ] Secrets scanned at commit; SCA and SAST on the diff.
- [ ] DAST runs authenticated, against a production-like deployment.
- [ ] Abuse tests live in the normal suite, not in a separate ritual.
- [ ] Baseline + new-findings policy prevents alert fatigue.
- [ ] Human testing has a threat model and a written scope.
