# Hermes on this machine

## Runtime

- Gateway runs as a **systemd user unit** `hermes-gateway.service` (active). Everything
  — CLI, TUI, Desktop, cron, messaging — is a client of that one process.
- Runtime Python lives under `~/.hermes/tools/python-3.14.9+…/`; the `hermes` command in
  `~/.local/bin` is a wrapper around `~/.hermes/hermes-agent`.
- Home: `~/.hermes`. Notables: `config.yaml`, `plugins/`, `skills` (symlink),
  `gateway.sock`, `cron/`, `logs/{agent,gateway,errors}.log`, `state.db`, `cache/`.

## Model and routing

- `model.default: deepseek-v4.1-flash`, `model.provider: opencode-go` (pay-per-token
  credits — not a subscription). Cost is a first-class constraint: prefer the cheapest route
  that completes the task and say why a heavier one was needed.
- `delegation.backend: default`. The `model_map` backend and its six routes
  (`fast/work/code/docs/heavy/free`) came from the `advanced-delegation` plugin and were
  removed on purpose. Do not re-introduce routes in config without re-installing that plugin;
  a dangling `delegation.backend` breaks **every** `delegate_task` before it starts.

## Plugins

- Location: `~/.hermes/plugins/<name>/`, usually a **symlink** into
  `~/.dotfiles/config/hermes/plugins/<name>/` for in-house ones.
- Load is opt-in: a plugin only runs if its name is in `plugins.enabled` in `config.yaml`.
- `plugins.enabled` currently lists entries whose directories no longer exist
  (`blender`, `caveman-shrink`, `caveman-voice`, `qqbot`, `task-intake`, `weixin`). They are
  inert but they are noise; check `ls ~/.hermes/plugins` before trusting that list.
- `hermes plugins enable|disable <name>` **reloads the gateway's plugin set in place**;
  tools registered by a reloaded plugin become available in the *next* session, commands
  immediately.
- Validate in-house code before enabling it:
  `hermes plugins validate <dir>` runs manifest, registration and security checks without a
  restart.
- In-house plugins present: `improve-prompt` (tool `improve_prompt`, command `/improve`,
  opt-in `!!` rewrite middleware).

## Skills

- `~/.hermes/skills` is a symlink to `~/.local/share/hermes/skills/config/hermes/skills`,
  which is the **`skills` git worktree** of the dotfiles repo (branch `skills`).
- Layout is `<category>/<skill>/SKILL.md`, e.g. `creative/hyperframes`, `design/design-concepts`,
  `system/system`. `SKILL.md` frontmatter carries `name`, `description` (≤ 60 chars),
  `metadata.hermes.{tags,category}`.
- `hermes skills list` / `hermes skills install <identifier>` / `hermes skills inspect`.
  Official skills install into the same tree and are versioned by the repo.
- A skill that a session already has in context does not reload when the file changes; start
  a new session.

## Config changes and reloads

```bash
hermes config get <dotted.path>       # read what is actually resolved
hermes config set <path> <value>      # writes config.yaml, keeps formatting
hermes config unset <path>
hermes plugins config <plugin>        # plugin settings, from config_schema
```

The agent itself **cannot** write `~/.hermes/config.yaml` (the tool refuses); use
`hermes config`. Gateway-side changes (plugins, providers) apply after
`hermes plugins enable/disable` or `systemctl --user restart hermes-gateway` — restarting the
gateway kills in-flight sessions, so prefer the reload path.

## Cron, kanban, gateway extras

`~/.hermes/cron/` holds scheduled jobs; the kanban board is a profile-scoped SQLite board
written by the gateway. Both survive a gateway restart; neither is a place to hand-edit
files without checking `hermes cron list` first.

## Troubleshooting order

1. `systemctl --user status hermes-gateway -n 30` — is the process alive and what did it log.
2. `~/.hermes/logs/agent.log` and `errors.log` — the actual failure, with a plugin or tool name.
3. `hermes plugins list` — is the plugin enabled *and* still on disk.
4. `hermes doctor` when the failure smells like environment or dependencies.
5. "a source update is unfinished; run `hermes update`" — a stale checkout notice; it does
   not block normal work, but finish the update before debugging anything weird.
