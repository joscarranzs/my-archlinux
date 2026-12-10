---
name: technical_documentation
description: Use when writing ADRs, API contracts or commit messages.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Documentation, ADR, API, Commits]
    category: software-development
    requires_toolsets: [file, terminal]
---

# Technical documentation

Writes the documents that outlive the code: ADRs, API contracts, README setup blocks, and
commit messages that say why. It does not write marketing copy, and it does not restate the
code in prose — the diff already does that.

## When to Use

- "documenta esto", "escribe un ADR", "actualiza el README", "mensaje de commit"
- A decision was made in chat or in a review and will be re-litigated in a month.
- An endpoint, flag, or config key changed and its documentation did not.
- Before publishing a repo, or after a breaking change.

## Prerequisites

- The real diff and the real decision. Documentation written from memory of the task is
  fiction with confidence.
- `git-workflow` for staging, amending and pushing; this skill only decides what the message
  and the docs say.

## How to Run

```text
/technical-documentation write the ADR for the queue decision and update the README
```

## Quick Reference

| Document | Lives in | Must answer |
|---|---|---|
| ADR | `docs/adr/NNNN-<slug>.md` | context, options, decision, consequences |
| API contract | `docs/api/<resource>.md` or an OpenAPI file | shape, errors, auth, rate limits, examples |
| README | repo root | what it is, how to run it, how to test it, where the docs are |
| Commit | the commit itself | what changed and why, in the imperative |
| Runbook | `docs/runbooks/<incident>.md` | symptom, check, fix, escalation |

## Procedure

1. **Identify the reader and their one question.** An ADR is read by the next engineer
   deciding the same thing; a README by someone with a clean clone and no context.
2. **ADR, four sections, no more**: Context (constraints with numbers), Options considered
   (with the rejection reason each), Decision (one), Consequences (what gets harder, what
   to revisit and when). Number it `NNNN`, never rewrite an accepted ADR — supersede it.
3. **API contract from the code, not from hope**: every field with type and nullability,
   every error code the handler can emit, auth requirement, pagination, and one real
   request/response pair. Note breaking changes explicitly.
4. **README setup block must be copy-pasteable**: exact commands in order, from a clean
   clone, and the version assumptions (`python 3.12`, `node 22`). If a step needs a secret,
   name the env var and where it comes from.
5. **Commit message**: Conventional Commits, lowercase scope, English, imperative, subject
   under ~72 chars, body explains the *why* when the diff does not (match the repo — see
   `git-workflow`). One logical change per commit.
6. **Update the doc that already exists** instead of creating a parallel one. Search first:
   `search_files` for the feature name under `docs/` and in the README.
7. **Delete what is now false.** A stale paragraph is worse than no paragraph; the reader
   trusts it.
8. **Verify the facts you wrote**: commands run, paths exist, field names match the code.

## Pitfalls

- **Documenting the implementation line by line.** It rots on the first refactor; document
  contracts, decisions, and the non-obvious *why*.
- **ADRs that are meeting minutes.** Options without rejection reasons are not analysis.
- **Editing an accepted ADR to match the new reality.** Supersede it with a new one.
- **README that only the author can follow** — missing the secret step, the migration, or
  the port.
- **Changelog prose in the commit subject** ("various improvements"). The subject is the
  change; the body is the reason.
- **Docs in a directory nobody loads.** If the repo has a docs convention, follow it; if it
  does not, propose one path and say why.
- **Invented examples.** An example request that does not work is a support ticket.

## Verification

```text
for p in $(git -C <repo> diff --name-only HEAD~1); do test -e "$p" && echo "ok $p"; done
```

Every path and command named in the doc exists and runs; the commit subject is a single
imperative sentence under 72 chars; no document describes behavior the code does not have.
