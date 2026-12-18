---
name: domain_boundaries_and_contracts
description: Use when defining module boundaries, contracts and errors.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Architecture, Contracts, Modules, Errors]
    related_skills: [software_architecture_design]
---

# Domain boundaries and contracts

Sets the rules that keep modules apart as a system grows: who owns what data, which imports are legal, how APIs and messages are versioned, and how errors cross a boundary without leaking libraries. Style selection and ADRs live in `software_architecture_design`; this skill enforces the result.

## When to Use

- "define module boundaries", "how should these modules talk", "API contract"
- "enforce dependency direction", "circular dependencies between modules"
- "error handling across modules", "stop leaking SQL or HTTP errors"

Don't use for: picking the style or recording the decision (`software_architecture_design`); mapping existing repo modules (`github_repo_architecture_mapping`).

## Prerequisites

Optional per stack: dependency-cruiser for JS/TS, import-linter for Python, ArchUnit for JVM; OpenAPI/JSON Schema/Protobuf tooling where contracts are generated. Python 3 stdlib for the bundled scan.

## How to Run

```
python3 scripts/boundary_scan.py src
```

Paste the matching CI rule snippets from `templates/dependency-rules.md` so forbidden imports fail the build.

## Quick Reference

| Topic | Covers | File |
| --- | --- | --- |
| Module boundaries | ownership, public surface, allowed edges, cycles, context mapping | `references/module-boundaries.md` |
| Contracts and versioning | schemas, compatibility modes, contract tests, tolerant reader | `references/contracts-and-versioning.md` |
| Error contracts | taxonomy, translation at the edge, RFC 9457, retries | `references/error-contracts.md` |
| CI rule configs | dependency-cruiser, import-linter, ArchUnit | `templates/dependency-rules.md` |
| Static scan | deep imports, barrel leaks, raw error leaks | `scripts/boundary_scan.py` |

## Procedure

1. List modules by business capability and give each one owned tables or collections, its own migrations and an explicit public surface; everything else is internal. Done when every module has a declared export list and no other module touches its storage.
2. Set the direction inside each module: inbound adapters call application, application calls domain, outbound ports are implemented by adapters. No cycles between modules or packages; shared code goes to an explicit published library. Rules in `references/module-boundaries.md`.
3. Choose the integration for each pair: a synchronous API when the caller needs an answer now, events when other modules react to a fact, never a shared database. Label each relationship with a context-map pattern.
4. Write the contract for every boundary: OpenAPI or JSON Schema or Protobuf plus a compatibility policy; additive changes first and a version bump only when breaking. Follow `references/contracts-and-versioning.md`.
5. Enforce mechanically: dependency-cruiser, import-linter or ArchUnit rules from `templates/dependency-rules.md` in CI, plus consumer-driven contract tests (Pact or schema validation) and the bundled scan.
6. Fix error handling at the edge: one shared taxonomy, adapters translate driver exceptions, and HTTP answers with `application/problem+json` fields from RFC 9457 and stable type URIs. No stack traces or PII. Details in `references/error-contracts.md`.
7. Manage change: additive schema first, deprecation announced with a sunset date, removal only in a major version; consumers deploy before breaking producers.
8. Run `scripts/boundary_scan.py src` and the architecture tests on every PR; a newly added forbidden import must fail the build.

## Pitfalls

- Two modules reading the same table is coupling even with separate code; own the data or publish an API.
- Deep imports into another module's internals bypass every contract; block them with lint instead of code review.
- A shared `utils` package becomes a hidden module everybody edits; make shared libraries explicit, small and versioned.
- Schema validation is not integration proof: consumer-driven contracts or tolerant readers catch what schemas cannot.
- Tolerant reading means ignoring unknown fields you do not need, not skipping validation at inbound trust boundaries.
- Protobuf field numbers are permanent; reserve removed numbers instead of reusing them.
- Translating infrastructure errors once at the adapter beats catching them in every use case.
- An RFC 9457 `type` is part of the contract: one stable URI per problem kind, never a stack trace or PII.
- A blanket `catch (e)` that rethrows a generic 500 destroys both the taxonomy and debuggability.
- Circular module dependencies mean either a missing abstraction or wrong boundaries; invert through a port.

## Verification

`scripts/boundary_scan.py src` exits 0, deliberately adding a forbidden import makes the CI rule fail, and error responses validate against the shared problem schema in tests.
