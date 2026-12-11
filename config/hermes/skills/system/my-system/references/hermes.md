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
versioned: `config/hermes/skins/` and `config/hermes/SOUL.md`. Restoring a machine means
reinstalling Hermes and re-applying a few settings (`hermes config set browser.engine auto`,
model, provider) — not copying the YAML.

Use `hermes config set KEY VAL`; never hand-edit `config.yaml`.

## Plugins

One local plugin, versioned in the dotfiles repo and symlinked into place:

- `handoff` — `config/hermes/plugins/handoff` → `~/.hermes/plugins/handoff`. Manual session
  handoff: `/note` is the only writer and the only trigger (the name `/handoff` is taken by a
  built-in Hermes command and the loader silently skips a colliding plugin command). It asks the
  session's own model, through the `side_question` lease, to rewrite `~/.hermes/handoff.md` from
  the whole transcript
  (Summary ≤300 / Done 200–500 / Remaining / Limitations ≤300 / References, in English, prose —
  the prompt forbids quoting the user verbatim). Nothing is written automatically and no path
  substitutes a transcript digest. The note is registered as a system prompt section, so every
  new session starts with it, whatever its last update was. `/note -n` (o `--new`) la empieza de
  cero: ignora la nota vieja que este chat lleva en el prompt y solo cubre la sesión actual.
  `hermes rotate` mints a session
  through the gateway's `session.create` RPC — a row written straight into SessionDB has no
  creation receipt and resumes as `error: not_found` — seeds the note as it stands (no rewrite),
  deletes the old session and re-execs into the new chat. State in `~/.hermes/handoff-state.json`,
  kept current by a bookkeeping `post_llm_call` hook that makes no model call.
  Needs the `llm.side_question` capability granted (`hermes plugins capabilities handoff`);
  without it `/note` writes nothing. Los hooks (`post_llm_call`) se cargan en el proceso de la
  sesión, así que un cambio en `__init__.py` entra en el próximo chat; los **comandos** los sirve
  el gateway de larga vida (`commands.catalog`), de modo que añadir o renombrar un comando exige
  recargarle los plugins (`gateway.control_socket.reload_gateway_plugins`, o `hermes gateway
  restart`) y reabrir el TUI para que repida el catálogo — el TUI no tiene tabla propia de
  comandos de plugin.

`hermes config get plugins.enabled` is `[handoff]`, and `~/.hermes/plugins/` otherwise holds only
`.install-metadata.json` (catalog provenance). The four earlier plugins (`improve-prompt`,
`saver-tokens`, `task-intake`, `teams`) were deleted in dotfiles commit `443d382` and are not
coming back.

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

- The worktree exists again: `~/.local/share/hermes/skills` on branch `skills`, pushed to
  `origin/skills` of `my-archlinux`. It holds `system/my-system` and
  `autonomous-ai-agents/skill-creator` only.
- `scripts/skills/validate-user-skills.py` does **not** exist on the branch; validate with
  `autonomous-ai-agents/skill-creator/scripts/check_skill.py <skill_dir>`.
- `~/.hermes/skills` is still a **real directory**, not that symlink, so the live copy and the
  versioned copy drift (`git-workflow` exists only live). Re-link only after moving the live-only
  skills into the worktree; `ln -sfn` over an existing directory nests the link inside it.
- Bundled skills were removed with `hermes skills opt-out --remove --yes`; the marker
  `~/.hermes/.no-bundled-skills` stops the installer and `hermes update` from re-seeding them.
  `hermes skills opt-in` reverses it.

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
