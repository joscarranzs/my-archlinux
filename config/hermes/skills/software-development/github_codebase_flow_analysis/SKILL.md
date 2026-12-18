---
name: github_codebase_flow_analysis
description: Use when tracing how a codebase flows end to end.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [GitHub, Codebase, Tracing, Pull Requests, Architecture]
    related_skills: [github_repo_architecture_mapping, autonomous_root_cause_investigation, git_and_github_workflow]
---

# GitHub Codebase Flow Analysis

Traces how a repository actually behaves at runtime by following one flow — entry point, routes, events and cross-file calls — to its side effects or response, then explains it using the code plus recent commits and PRs. Read-only; the static structure map belongs to `github_repo_architecture_mapping`, diagnosing a live failure to `autonomous_root_cause_investigation`.

## When to Use

- The user asks how a request, command, event or job works end to end, or where a feature lives.
- Onboarding, preparing a change, or understanding why the current shape exists.
- A recent merged PR changed behaviour and the flow has to be re-explained.

Don't use for: whole-repo module inventories; editing code or fixing bugs.

## Prerequisites

Local clone (preferred) or `gh` authenticated for remote reads/history. `search_files`, `read_file`, `terminal`; `gh 2.107.0` (`gh pr list/view/diff`, `gh api`) and `git 2.56.1` here. Entry candidates come from the manifest scripts, router registrations or CI workflow file.

## How to Run

Name trigger and effect → find the entry → walk hop by hop with `read_file` → note data and side effects → correlate with recent commits/PRs → fill `templates/flow-trace.md`. Entry patterns and history commands in `references/flow-tracing.md`.

## Quick Reference

```bash
gh pr list --state merged --limit 20 --json number,title,mergedAt
gh pr view <n> --json title,body,files,commits,mergedAt
gh pr diff <n> --name-only
git log --oneline -12 -- <path>
git log -S '<symbol>' --oneline
git blame -L <start>,<end> <file>
```

## Procedure

1. **Define one flow with its boundaries.** Trigger (HTTP method/path, CLI command, UI event, queue message, cron) and terminal effect (response, DB write, email, file, redirect). One flow per document.
2. **Locate the entry point.** From manifests (`[project.scripts]`, `bin`, scripts), router registration (`@app.route`, `@router.get`, route files), Go handlers, scheduled jobs, webhooks, event listeners. `search_files` for route decorators/registration calls, then `read_file` to list the exact endpoints.
3. **Walk the chain with evidence.** At each hop `read_file` the function and record `file:line`, inputs, outputs and side effects (DB/cache/network/file/env). Follow imports, middleware, hooks, dependency injection and plugin registries; skip dead ends with a note. Never infer a hop from a symbol name alone.
4. **Track data and state.** Request schema → validation → domain model → persistence; note where errors are raised or swallowed, where auth/authorisation runs, transaction boundaries, retries/timeouts, config keys for external services.
5. **Mark meaningful branches.** Main path first, then edge paths (cache hit/miss, feature flag, retry, error path). Keep the diagram readable; nobody reads a 60-node graph inline.
6. **Bring in history.** `git log --oneline -10 -- <path>`, `git log -S '<symbol>' --oneline`; `gh pr list --state merged --limit 20 --json number,title,mergedAt`; open the PRs that touched these files with `gh pr view <n> --json body,files` and `gh pr diff <n> --name-only`. Explain why the flow looks this way and whether a recent merge changed a leg; cite PR numbers and SHAs in the document.
7. **Validate the story.** Every hop points to an existing `file:line`; unresolved hops go under open questions, never invented. When the project runs locally, a read-only smoke command or existing test may confirm the entry; do not modify production code to trace.
8. **Write the flow.** Fill `templates/flow-trace.md`: numbered steps, call diagram, side-effects table, branches, history notes, open questions.

## Pitfalls

- Duplicate filenames in monorepos: confirm by import path, router registration and directory, not by name alone.
- Framework magic (decorators, DI containers, proxies, generated routes, Next.js conventions) hides hops; read registration and config files too.
- Async work is part of the flow: follow both producer and worker/consumer (queue, thread, task, webhook).
- PR titles mislead: open the diff/changed files before claiming a PR changed the flow.
- Remote-only analysis: read files through `gh api -H 'Accept: application/vnd.github.raw' repos/{owner}/{repo}/contents/<path>` or clone; code you did not open is unverified.
- `gh search code` uses the legacy engine; use it to find candidate paths, then read them.
- Errors swallowed by broad catches still route data; mark them as hops instead of ignoring the branch.

## Verification

The trace starts at a named entry with `file:line`, ends at a stated effect, every hop was read in the session, and history notes cite PRs/commits that really touched those files.
