# Repository architecture map

- Repo: <owner/repo> @ <branch> — commit <short sha>
- Purpose: <one paragraph, verified against README/manifest>
- Stack: <languages, runtime, package manager, versions>

## Top-level layout

| Path | Role |
| --- | --- |
| `<src/>` | <...> |

## Modules

| Module | Path | Responsibility | Layer | Public surface |
| --- | --- | --- | --- | --- |
| <name> | `<path>` | <what it does> | interface / application / domain / infrastructure / tooling | <exports, routes, CLI> |

## Layers and dependency edges

- `<module A>` → `<module B>` (`<file:line>` or manifest reference)
- External dependencies: <grouped by purpose, cited to manifest>

## CI/CD and automation

| Workflow / file | Trigger | What it validates or deploys |
| --- | --- | --- |
| `.github/workflows/<file>` | `<on>` | <commands / target> |

## History context

- <PR #n / commit — structural change and date>

## Risks and open questions

- <unverified gap and what would resolve it>
