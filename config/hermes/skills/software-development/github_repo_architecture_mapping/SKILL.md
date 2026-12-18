---
name: github_repo_architecture_mapping
description: Use when mapping a repo's modules, layers and dependencies.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [GitHub, Architecture, Dependencies, CI]
    related_skills: [github_codebase_flow_analysis, git_and_github_workflow]
---

# GitHub Repo Architecture Mapping

Builds a map of a GitHub repository before it is changed or explained: file tree, manifests, CI/CD workflows, docs, module boundaries, layers and dependency edges. Read-only reconnaissance; runtime call paths belong to `github_codebase_flow_analysis`, and git/PR operations to `git_and_github_workflow`.

## When to Use

- The user asks what a repository is, how it is structured, or how to orient before contributing.
- Preparing a change or review in an unfamiliar repo or monorepo.
- Updating the map after a migration or a large merged PR.

Don't use for: tracing one request/event end to end; editing code or the repo settings.

## Prerequisites

`gh auth status` logged in when using GitHub; `git` and either a local clone or `gh` for remote metadata. `gh 2.107.0`, `git 2.56.1`, `tree` are available here; `ctags`, `cloc`, `tokei`, `ast-grep` are NOT installed — check with `command -v` and do not assume them. Use `search_files` and `read_file` for local inspection.

## How to Run

Inventory tree → read manifests → map CI/CD → assign modules and layers → draw dependency edges → write the map and verify every claim against a path. Commands and per-ecosystem tables live in `references/mapping-playbook.md`; output skeleton in `templates/architecture-map.md`.

## Quick Reference

```bash
gh repo view <owner>/<repo> --json name,description,primaryLanguage,languages,defaultBranchRef,licenseInfo,repositoryTopics
gh api repos/{owner}/{repo}/git/trees/{branch}?recursive=1 --jq '.tree[].path'
gh search code 'pattern' --repo <owner>/<repo> --json path,url   # legacy engine, no regex
git ls-files | wc -l
tree -L 2 -I 'node_modules|.git|dist|build|vendor|__pycache__'
```

## Procedure

1. **Frame the question.** Whole repo or one service/package; what the map must answer (module boundaries, layers, dependency edges, CI truth). One repo per map.
2. **Inventory the tree.** Local: `git ls-files` or `search_files(target='files')`, skipping generated and vendored trees. Remote only: `gh api repos/{owner}/{repo}/git/trees/{branch}?recursive=1 --jq '.tree[].path'` (keep query params in the URL so the request stays GET). Record top-level layout: apps, packages, services, src, tests, docs, `.github/`.
3. **Read the manifests.** Per `references/mapping-playbook.md`: `package.json`/workspaces, `pyproject.toml`, `go.mod`, `Cargo.toml`, `pom.xml`, `composer.json`, `Gemfile`, `flake.nix`. Manifests give language, package manager, entry points (`bin`, scripts), workspace boundaries and external dependencies; lockfiles give exact versions only.
4. **Map CI/CD and automation.** `.github/workflows/*.yml` (on triggers, jobs, steps, deploy), CODEOWNERS, dependabot, Dockerfile/compose, Makefile/justfile. Workflows reveal the authoritative test, lint, build and deploy commands per module; treat them as architecture evidence.
5. **Assign modules and layers.** Group paths by domain/package; label each module with a layer (interface/entry, application, domain, infrastructure, config, tests/tooling) from what the code does, not from the folder name. Check import direction with `search_files` on imports; flag cycles, cross-layer imports and duplicate utilities.
6. **Extract dependency edges.** Internal edges from import statements and workspace manifests (monorepos: per-package manifests, `workspace:*`, Cargo members, go.work); external dependencies grouped by purpose, not pasted wholesale. Cite manifest lines for external edges.
7. **Cross-check docs against reality.** README/docs describe intent; manifests, CI and code describe what runs. Contradictions are findings — note them instead of smoothing them over.
8. **Write the map.** Fill `templates/architecture-map.md` (layout, modules table, layers, edges, CI table, history, open questions). Every statement cites a path or workflow file you opened with `read_file`; gaps go under open questions.

## Pitfalls

- Generated or vendored code (`node_modules`, `dist`, `vendor`, build/docs output) is not source architecture; exclude it from the graph.
- A monorepo's root manifest does not describe every package; read each workspace manifest.
- A README or diagram can be stale; code, manifests and CI win when they disagree.
- `gh search code` uses a legacy engine and has no regex (per gh manual); for exact content use a clone and `search_files`.
- Private repos need `gh auth status` and matching permissions; 404 is not proof the repo is missing.
- `gh api` switches to POST when `-f`/`-F` parameters are added; use URL query strings for GET filters.
- Do not present a static map as runtime behaviour; request/event paths are `github_codebase_flow_analysis`.

## Verification

Every top-level module appears with its path, layer and public surface, the CI/CD table covers every workflow file, dependency edges point at import statements or manifest lines, and each claim was checked against a file read in the session.
