# Hermes on this machine

## Runtime

| | |
|---|---|
| Model | `deepseek-v4.1-flash` |
| Provider | `opencode-go` — `https://opencode.ai/zen/go/v1`, `chat_completions` |
| Home | `~/.hermes` (default profile, no other profiles) |
| Gateway | systemd user unit `hermes-gateway.service` (written by the CLI, not by dotfiles) |
| Surface | Ink TUI |

`~/.hermes/config.yaml` is **not** tracked in the dotfiles repo: the agent rewrites it on nearly
every `hermes config set`, so versioning it would commit a machine-specific 112 KB file. What is
versioned: `config/hermes/plugins/` (symlinked into `~/.hermes/plugins/`), `config/hermes/skins/`,
and `config/hermes/SOUL.md`. Restoring a machine means reinstalling Hermes and re-applying a few
settings (`hermes config set browser.engine auto`, model, provider) — not copying the YAML.

Use `hermes config set KEY VAL`; never hand-edit `config.yaml`.

## Local plugins

Symlinked from the repo, so they stay editable in place:

- `improve-prompt` — prompt rewriting
- `saver-tokens` — context/token reduction
- `task-intake` — task framing
- `teams` — present in the repo tree

Catalog-installed plugins (e.g. `advanced-delegation`) are **not** tracked here; their provenance
lives in `~/.hermes/plugins/.install-metadata.json`, reinstall with
`hermes plugins install <name>`.

## Skills storage — currently off the documented path

Documented workflow (`README.md` of the `skills` orphan branch): the branch holds only
`config/hermes/skills/<category>/<name>/`, attached as a worktree and symlinked:

```bash
git worktree add ~/.local/share/hermes/skills skills
ln -sfn ~/.local/share/hermes/skills/config/hermes/skills ~/.hermes/skills
python3 scripts/skills/validate-user-skills.py \
  --tree ~/.local/share/hermes/skills/config/hermes/skills
```

Live state as of 2026-12-09:

- `git -C ~/.dotfiles worktree list` reports the worktree **prunable**; `~/.local/share/hermes/skills`
  does not exist. Re-attach with `git worktree prune` then the `git worktree add` above.
- `~/.hermes/skills` is therefore a **real directory**, not that symlink.
- Bundled skills were removed with `hermes skills opt-out --remove --yes`; the marker
  `~/.hermes/.no-bundled-skills` stops the installer and `hermes update` from re-seeding them.
  `hermes skills opt-in` reverses it.
- The branch still carries the hand-written library (18 `SKILL.md`): `clean-code`, `code-review`,
  `creative/hyperframes`, `design/design-concepts`, `documents/utp-docs`, `dotfiles-release`,
  `hermes-plugin-craft`, `hermes-vendor-patches`, `project-analysis`, `project-architecture`,
  `project-engineering`, `security`, `security-tests`, `session-context`, `software-development`,
  `software-testing`, `system/system`, `task-panel`.

Beware `ln -sfn src ~/.hermes/skills` while that path is still a directory: it nests the link
inside instead of replacing it. Remove/rename the directory first (its content is the
`.no-bundled-skills` marker plus any live-only skills).

`system/system` on that branch covers much of the same ground as this skill; merge rather than
maintain two drifting copies.

## Session context

`scripts/session/context.py`, exposed as `context` in `~/.local/bin`, keeps verified session state in
`~/.hermes/session-state.db` (never committed):

```bash
context resume --last 1          # first action of a session
context capture -- <cmd>         # record a measured result
context pending                  # open items
context close --summary "..."    # last action before stopping
```

The `session-context` skill on the `skills` branch defines the full workflow.

## Budget discipline (from `~/.dotfiles/AGENTS.md`)

Pay-per-use credits, **no premium route configured on purpose**. Context length × turns is the bill;
output is ~0.5% of billable volume. Shrink what the agent reads, never what it writes.

Delegation routes via `delegate_task(option=...)`: `fast` (qwen3.7-flash, default), `work`
(deepseek-v4-flash), `code` (qwen3-coder-next), `docs` (glm-flash), `heavy` (deepseek-v4-pro,
~12× `fast`), `free` (longcat-2.5). Default to doing the work yourself; a child costs 10–20k tokens
before it does anything, and `max_spawn_depth=1` means it cannot delegate further.

Check spend with `hermes insights --days 7` and `hermes usage`.
