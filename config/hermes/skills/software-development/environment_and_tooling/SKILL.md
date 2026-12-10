---
name: environment_and_tooling
description: Use when setting up toolchains, deps, containers or builds.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Tooling, Dependencies, Containers, Build]
    category: software-development
    requires_toolsets: [terminal, file]
---

# Environment and tooling

Gets a project runnable and reproducible on this machine: interpreters, virtualenvs, package
managers, containers, build tasks, services. Git operations are not here — `git-workflow`
owns those. It does not write application code.

## When to Use

- "no me arranca", "instala las dependencias", "monta el docker", "el build falla"
- A repo's README assumes tools this box does not have.
- Lockfile and manifest disagree, or a build works in one directory and not another.
- Before adding a dependency or bumping a runtime.

## Prerequisites

- Know what exists before installing: `command -v <tool>` for each tool the README names.
- On this box: `uv`, `python3`, `node`, `pnpm`, `docker`, `jq`, `rg`, `gh`. Not installed:
  `pytest`, `ruff`, `eslint`, `prettier` — run them through the project (`uv run --with`,
  `pnpm exec`) instead of polluting the system.

## How to Run

```text
/environment-and-tooling get this repo running from a clean clone
```

## Quick Reference

| Need | Command |
|---|---|
| What is installed | `command -v uv node pnpm docker jq` |
| Python env | `uv sync` (lockfile) or `uv venv && uv pip install -e .` |
| One-off tool | `uv run --with pytest pytest -q` |
| Node deps | `pnpm install --frozen-lockfile` |
| Container | `docker compose up -d --build` / `docker build -t <tag> .` |
| Ports in use | `ss -ltnp \\| rg <port>` |
| Service logs | `journalctl --user -u <unit> -n 50 --no-pager` |
| Env vars | read `.env.example`, never commit `.env` |

## Procedure

1. **Inventory before installing.** Read the manifest, the lockfile, `.tool-versions`,
   `.python-version`, `.nvmrc`, `Dockerfile`, and `README` setup block. List what is missing.
2. **Prefer the repo's declared toolchain** over a global install: `uv sync`, `pnpm install
   --frozen-lockfile`, `docker compose`. Frozen lockfiles are the reproducibility contract;
   never `--no-frozen-lockfile` to make an error go away.
3. **One environment per project**, never a shared global venv. `uv venv` in the repo root is
   the default here.
4. **Secrets come from the environment.** Copy `.env.example` to `.env`, fill it from the
   user or from `~/.hermes/.env`, and never print values. A missing secret shows up as a
   confusing runtime error, not as a config error.
5. **Build with the same command CI uses** (`just build`, `make`, the workflow file's `run:`
   line). A local build that differs from CI is not a build.
6. **Reproduce failures from a clean state** before patching: `git status` clean, fresh env,
   no caches (`docker system df`, `pnpm store`). Half the "works on my machine" bugs are
   stale caches.
7. **Record what you changed on the machine** (installed package, service enabled, env var)
   in the report — the box is shared with the desktop config.

## Pitfalls

- **`sudo pip install` into the system Python** on Arch: it breaks pacman-owned files. Use
  `uv` or a venv; system packages go through `pacman -S`.
- **Installing a tool globally because the repo did not declare it.** Add it to the dev
  dependencies and run it through the project instead.
- **`sudo docker`.** `docker` is on PATH for this user; needing sudo means the socket/group
  is wrong, not that you should escalate.
- **Port already bound** by another project (`ss -ltnp`), which looks like a code bug.
- **Lockfile churn** from a different package-manager version than the repo's — check
  `packageManager` in `package.json` or the lockfile version.
- **`--force`, `--no-verify`, cache wipes** used as first resort; they hide the cause and
  leave the environment unreproducible.

## Verification

```text
<the repo's own build command> ; echo "exit=$?"
```

Exit 0 from a clean clone with the lockfile untouched (`git status` shows only intended
changes), plus one run of the project's test command via `uv run` / `pnpm exec`.
