# Hermes Agent patches

Hermes Agent installs from a detached-HEAD git checkout at `~/.hermes/hermes-agent`.
`hermes update` overwrites the working tree, so local fixes live here as patches and
are re-applied by `apply.sh`.

```
patches/hermes-agent/apply.sh          # apply everything, rebuild the TUI bundle
patches/hermes-agent/*.patch           # one file per fix
```

`apply.sh` is idempotent: a patch that applies in reverse is already in place and is
skipped. Run it after every `hermes update`.

## 0001 — Shift+Enter inserts a newline inside Herdr panes

Herdr runs every pane with `TERM_PROGRAM=herdr` and `TERM=xterm-256color`. Neither
value matched the extended-key allowlists in Hermes, so the app never asked the
terminal to report modified keys, and Shift+Enter arrived as a bare `CR` — the
composer submitted instead of breaking the line.

The patch adds `herdr` to both allowlists:

| File | Symbol |
| --- | --- |
| `hermes_cli/cli_terminal_input.py` | `_terminal_supports_extended_enter_keys` |
| `ui-tui/packages/hermes-ink/src/ink/terminal.ts` | `EXTENDED_KEYS_TERMINALS` |

Herdr re-encodes modified keys for the app inside the pane, so the push is safe there.
Verified with the pane's exact environment: the CLI now writes `\x1b[>1u\x1b[>4;2m`,
and neither a bare `xterm-256color` nor Ghostty changed behaviour.

The desktop app needed no patch: `apps/desktop/src/app/chat/composer/index.tsx` already
submits only when `!event.shiftKey`.

## 0002 — Priority is a rank: one active card per rank

Two active cards could share a priority. `task_intake` checked before filing, the CLI did not,
and `kanban edit --priority` could collide with either. The panel paints the rank as the order
of the list, so a duplicate reorders it silently.

The invariant now lives where it cannot be bypassed — a partial unique index on `priority` —
and the dialog stays in the CLI, where the caller can act on it:

| File | Symbol |
| --- | --- |
| `hermes_cli/kanban_db_connect.py` | `_migrate_add_optional_columns` (index + legacy dedupe) |
| `hermes_cli/kanban.py` | `_priority_holder`, used by `_cmd_create` and `_cmd_edit` |
| `tests/hermes_cli/test_kanban_unique_priority.py` | the six cases below |

The index is partial on status (`priority > 0 AND status NOT IN ('done','archived')`), so a
finished card keeps its rank while freeing the slot. A board written before the constraint may
already hold duplicates, so the migration demotes all but the earliest (`created_at`, then `id`)
first: without that pass the index insert fails and the board never opens.

Verified: six new pytest cases (create, edit, editing to its own rank, `done` freeing the rank,
legacy dedupe plus index, the DB layer refusing a second holder) and the existing kanban CLI
suite, 16 passed together; the patch round-trips through `apply.sh` on a clean tree, rebuilt
`dist` included; a live `hermes kanban create --priority 2` answers
`priority P2 already in use by t_…; reprioritize first` and writes nothing.

A status change back from `done` is guarded by the index alone — a raw `IntegrityError` rather
than a sentence. No CLI path does that today, so no speculative check was added.


## TUI layout — Claude Code transcript markers

The Ink TUI opened every assistant block with the skin's tool prefix and marked tool rows with
`⚡`, which reads as three different columns down the transcript. The markers now follow Claude
Code's: `⏺` opens assistant and tool rows, `✻` marks system/reasoning rows, and the user row keeps
the composer's own prompt symbol (it is the echo of what was typed, and the vendored contrast test
asserts it).

| File | Symbol |
| --- | --- |
| `ui-tui/src/domain/roles.ts` | `ROLE` |
| `~/.dotfiles/scripts/hermes/tui-patch.py` | group `markers` |

Glyphs are literals, not `t.brand.*`, because this is layout and must not depend on the active skin:
the theme stays whatever `display.skin` says. `tui-patch.py` re-applies it on every launch (the
wrapper runs it before `exec`), so `hermes update` cannot lose it.

Verified: `npx tsc --noEmit`, `npx eslint`, the full vendored suite at 2097/2097, the patch
round-trips from the upstream shapes (`markers: fresh` → `patched`), the rebuilt `dist/entry.js`
carries `\u23FA`/`\u273B`, and a live TUI turn rendered `❯ responde solo OK` / `⏺ OK` / `✻ /exit`.
