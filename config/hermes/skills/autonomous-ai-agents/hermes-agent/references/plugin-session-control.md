# What a plugin can do to a session, and how to write one

Answering "can a plugin do X to the chat" needs the API surface, not a guess. Verified against
the source; re-check with `hermes_cli/plugins_context.py`, `hermes_cli/plugins_dispatch.py` and
`hermes_state.py` when a release may have moved things.

## Registration surface

| Call | Gives the plugin |
|---|---|
| `register_tool(name, toolset, schema, handler)` | a tool in the session's toolset |
| `register_command(name, handler, ...)` | an in-session slash command (cannot shadow a built-in; refused with a warning) |
| `register_cli_command(name, help, setup_fn, handler_fn)` | `hermes <name> …`, outside any session |
| `register_hook(hook_name, callback, hold_stream=...)` | lifecycle callbacks (`post_llm_call`, tool/aux hooks) |
| `register_middleware(kind, callback)` | rewrite a request payload or wrap execution |
| `register_system_prompt_section(id, content, position=..., max_chars=...)` | text frozen into EVERY new session's prompt (≤4000 chars) |
| `register_context_engine(engine)` | replace the built-in compressor (one per profile) |
| `register_session_env(names, resolver)` | env vars for each session's tool subprocesses |
| `emit(event, payload)` | plugin-namespaced events to other plugins |

## A slash-command handler receives

`fn(raw_args)` plus whichever of these it names as parameters: `source`, `session_id`,
`session_key`, `platform`, `side_question_token`. Anything else must come from config or disk.
**Its return value is printed**, not executed: on the CLI the dispatcher ends in
`_cprint(str(result))`. There is no directive that moves the UI.

## Hook callbacks

Called as `callback(**payload_kwargs)`, filtered to the parameters the callback declares — so
`def cb(session_id="", **_)` is the safe shape and unknown future fields never break it.
Payload keys that matter: `post_llm_call {session_id, model, platform, side_question_token}`,
`on_session_end {session_id, turn_id, completed, failed, interrupted}`,
`on_session_open {session_id, platform, reason}`, `on_session_delete`, `post_tool_call
{tool_name, args, result}`, `post_compaction`. `pre_tool_call` is fail-closed on timeout; do not
put slow work there.

## The two session-level primitives

- **`side_question_token`** — a one-shot lease on the live turn snapshot (60 s, voided when the
  next turn starts). Redeem it for exactly one text-only model call (`ctx.side_question`) or one
  detached background prompt (`ctx.fork_session`). `fork_session` is the background-review
  pattern: whitelisted tools, detached persistence, no visible chat. It is not a new session the
  user can type into.
- **`hermes_state.SessionDB`** — `append_message`, `end_session`, `delete_session`,
  `get_session`, `set_session_title`, `get_messages`. Reads and edits of an existing session; it
  stays the plugin-facing surface until `persistence_assembly.open_persistence` replaces it, so
  keep every DB call in one module and the migration touches one file.
- **`SessionDB.create_session` does NOT produce a resumable session.** It writes a bare row with
  no creation receipt, route or policy, so the owner refuses to attach it and `hermes --resume
  <id>` prints `error: not_found` (the TUI opens with no model and no history). Mint through the
  owner instead:

  ```python
  from hermes_cli.gateway_client import connect_gateway

  async def create() -> str:
      async with connect_gateway() as client:   # ensures a gateway, starting one if needed
          r = await client.rpc("session.create", source="cli", cwd=os.getcwd(),
                               follow_profile_config=True)
      return r["stored_session_id"]

  session_id = asyncio.run(create())           # sync caller only: CLI subcommand
  SessionDB().append_message(session_id, "user", seed_text)
  ```

  The canonical param set is closed and has **no `messages`/seed list** (the `SeedMessage` array
  exists only in the desktop contract), so seed with `append_message` after the mint. An explicit
  `title: null` is refused as `invalid_params`: omit the key instead of passing None, same for
  `cwd`. If the RPC raises there is no owner to serve it — open a plain new chat and let a system
  prompt section carry the context.

## The hard limits

1. **No API switches the live session.** `/new`, `/clear`, `/resume`, `/branch` are built-ins
   owned by the CLI/TUI process. A plugin can create the row, not move the user into it.
2. **Deleting the session you are inside is guarded.** `delete_session(...,
   exclude_active_write_guards=True)` raises `SessionActiveWriteGuardError` while a turn lease or
   compression lock is live; without that flag the row is deleted under a running writer. Delete
   later, or archive now and purge once the process is gone.
3. **A system prompt section is frozen per session**, bounded to 4000 chars — enough for a
   handoff summary, not for a transcript.
4. **`sessions prune` only reaches ended sessions.** Open rows with zero messages are skipped by
   design; remove them one at a time with `hermes sessions delete <id> --yes`.

## Authoring: the layout that validates

```
<HERMES_HOME>/plugins/<id>/
  plugin.yaml     name, version, description, author, provides_hooks, capabilities
  __init__.py     register(ctx) — auto-discovered; no `entry:` field exists
  cli.py          optional: setup(parser) + run(args) for the CLI subcommand
  store.py        optional: all storage and session minting in one place
  README.md
```

`provides_hooks` is checked against what `register()` actually registers, so a list that drifts
from the code fails validation. Never hand-roll a session id: `session.create` returns the id the
owner keyed its row and receipt by (`local-<hash>` for local sessions), and a minted
`YYYYMMDD_HHMMSS_<6 hex>` id is what `hermes_cli/session_lost_and_found.py` reads as a salvage row.
Importing the private minter is flagged by validation too.

## Capability consent

Declaring a capability in `plugin.yaml` grants nothing. `hermes plugins enable <id>` in a
non-interactive shell prints "capabilities NOT granted" and moves on, so grant explicitly:

```bash
hermes config set plugins.entries.<id>.granted_capabilities '["llm.side_question"]'
hermes plugins capabilities <id>      # declared vs granted
```

`ctx.side_question` returns None without the grant, so check the grant before promising anything
that depends on it. A missing lease must not be answered with a heuristic digest of the
transcript: when the artifact is prose a human reads (a handoff, a review, a changelog), a pasted
digest quotes the user back at themselves and is worse than the previous artifact left in place.
Keep the last model-written copy, count the failed attempt in the state file, and retry on the
next turn; a plugin with no artifact at all says so once, in a warning.

## Validate, then test without a live turn

- `hermes plugins validate <dir>` runs `register()` in isolation, compares declared hooks and
  tools with the registrations, warns on private core imports, and notes that in host isolation
  `register_cli_command` is wired into the local CLI parser rather than the plugin host. It takes
  the plugin DIRECTORY, not the plugin id: the id form answers `<id> is not a directory`.
- **When an edit takes effect:** the plugin module is imported by the session's agent process, so
  a change to `__init__.py` or `store.py` lands in the next chat, not in the one you edited from —
  the long-lived gateway is not where `post_llm_call` fires. Restarting the gateway does nothing
  for a hook edit; a new session is the reload. Say that to the user instead of telling them to
  restart a service. **Commands are the other half:** the palette comes from the gateway
  (`commands.catalog` → `tui_gateway.command_discovery.command_catalog`, fed by
  `get_plugin_commands()`), and the TUI ships its own hardcoded `SLASH_COMMANDS` table that never
  contains a plugin command — so a newly registered or renamed command stays invisible until the
  gateway re-reads the plugin. Reload it without dropping the chat:
  `python -c "from gateway.control_socket import reload_gateway_plugins; from hermes_constants import get_hermes_home; from pathlib import Path; print(reload_gateway_plugins(Path(get_hermes_home())))"`
  — `reloaded: True` and the plugin's `activated_now.gateway_commands` are the proof;
  `hermes gateway restart` is the fallback when no socket answers. The client still holds the
  catalog it fetched on connect (it refetches on a session change; `/reload` is MCP-only), so the
  user reopens the TUI afterwards. A "my slash command does not appear" report is this, not a
  broken plugin. Corollary: while the editing chat is still open, the OLD module keeps running
  and can overwrite the live artifact on its own schedule — if the old code had an automatic
  writer, re-check the file and rewrite it before handing the user a rotation.
- Registration test: a stub `ctx` that records attribute calls proves the registration set
  (`register_system_prompt_section`, hooks, commands) without a session.
- Failure-path test: a stub `ctx` whose `side_question` returns prose, raises, and returns a reply
  without headings, each in its own run — assert the model reply lands with every section and that
  the other two leave the previous artifact byte-identical. Point the plugin's note/state paths at
  a temp dir **before** calling the write path: a fake-`ctx` call runs the real writer, so an
  unpatched probe overwrites the live note and stamps `session_id` with the fake id the CLI then
  tries to replace. Restore or re-import afterwards — a monkeypatched `store` submodule stays
  patched in `sys.modules` across probe cells, so `importlib.reload(sys.modules['<pkg>.store'])`
  before touching the real store again.
- Minting test: `hermes <cmd> --no-exec --no-delete` mints without deleting or exec-ing. Assert
  the seeded row byte for byte against `<header> + <artifact body>` (read it back from
  `SessionDB.get_messages`, count the rows: exactly one, role `user`), and check the artifact file's
  hash and mtime are unchanged — a seeding command that rewrites the artifact is the regression
  this catches. Then delete the probe session and clear `pending_id`, or the next real run reuses
  it.
- The `exec` path replaces the process, so smoke-test it with stdin closed and a timeout
  (`hermes <cmd> --no-delete </dev/null`), never with a chat open.

## Summarising a transcript for the next session

The note covers the **whole session**, from its first request to the last exchange. A summary of
the tail is not a handoff: the next chat opens already having lost the beginning. Two reads
decide whether that holds:

- **Read the transcript, not the live context.** `get_messages(session_id, limit=None)` defaults to
  `TranscriptView.ACTIVE`, which hides the rows a compaction archived — on a compressed session the
  note then silently starts at the compaction boundary. Pass `include_compacted=True`
  (`TranscriptView.DISPLAY`: live + archived, deduped to one row per logical message).
  `include_inactive=True` (`ALL`) also returns rewound rows from an abandoned branch; do not use it
  for a narrative.
- **Give the model the arc, not just the lease.** The `side_question` lease carries the turn's live
  context, which after compression is a compaction summary plus the recent turns. Append a ledger
  of every user request, read from the stored transcript, to the prompt. The lease refuses a
  prompt over `MAX_PROMPT_CHARS` (4096), so clamp it: past ~12 requests keep the first 6 and the
  last 10 and state how many were dropped.

Then the note itself:

- **A session header**: stamp, platform, model, cwd, turn count, and the tool mix actually used
  (`mcp__figma__use_figma ×13, terminal ×22`). It tells the next run which surface the work lived
  in, and it is the only cheap hint about scope.
- **Requests, not a transcript**: deduplicated user turns, markdown stripped, harness messages
  skipped — an out-of-band marker, a replayed context block or a compaction summary is not the
  user talking, and a 160-char cut of one lands mid-word in the note.
- **Files from every call shape**, not just the top-level `path`/`file_path` keys.
- **Open work**: the last request is still in flight when the transcript ends on a user turn or a
  tool result; that single line is what the next session actually needs.
- **A schema with budgets, enforced in code.** Ask the model for the exact section names and char
  limits the user picked (Summary / Done / Remaining / Limitations / References is the shape this
  user wants, written in English), then clamp each section to its budget after the reply. A model
  told "at most 300 characters" overshoots; a reply carrying none of the sections is discarded and
  the previous note stays. Two prompt rules carry the quality: state that the note is a rewrite
  and that the request ledger is source material, never text to reproduce, because a model handed
  a list of the user's own requests will paste them into `Summary` unless told not to; and give
  the rewrite its own cadence instead of only a session-end one (first turn, then every N turns),
  so a session that dies early still ships a note. **This user wants the opposite: a manual trigger
  and nothing automatic** (see "Manual trigger, not a cadence" below) — ask before adding a
  cadence to an artifact they read.

### Manual trigger, not a cadence

The artifact a human reads (handoff note, review, changelog) is written **only** when the user runs
`/note`-style command. This user removed an automatic every-N-turn pass and the session-end writer
on purpose: they want to control when the context is regenerated. So:

- One slash handler is the only writer. It redeems `side_question_token`, rewrites the file in
  place, and **never** mints or switches a session — a slash handler cannot move the live chat.
- Keep a CLI subcommand (`hermes rotate`) that **seeds the artifact as it stands** into a new chat.
  It must not rewrite it: rotation is transport, the trigger is composition.
- The lifecycle hook that survives is bookkeeping only — record session id, model, cwd and turn
  count so the CLI subcommand knows which session it is replacing. No model call, no write.
- Say in the handler's reply what happened (sections written, char count, file path) and which
  command opens the fresh chat; a bare "done" leaves the user guessing whether it ran.
- Offer a "start from zero" flag (`/note -n`, aliased `--new`/`--fresh`): a session opened from the
  previous artifact carries it in the system prompt, so an ordinary rewrite can fold finished
  topics into fresh context. Prepend a directive that the injected section describes closed work,
  that the note covers only this conversation, and that topics appearing only there are dropped;
  the seeded row is already skipped by the transcript scan (`<!-- handoff from … -->` is a
  synthetic marker), so nothing leaks through the ledger. Reply differently for the two modes so
  the user sees which one ran.

A failed attempt keeps the previous artifact and says so; there is no digest to fall back to.

Nothing but the model writes the note: no deterministic writer, not on a failed lease and not at
session end. A heuristic that runs on the way out silently downgrades every handoff, and the
damage shows up as "the context is poor" long after. Record which session wrote it (`note_session`
in the plugin's state file), and if a lifecycle hook exists at all, let it only log a warning.

## Pitfalls

- **A swallowed `logger.debug` hides a dead path for weeks.** A failed model call logged at debug
  looks identical to "nothing to write yet"; log the failure and the reason at WARNING
  (`side_question failed: …`, `no lease on this turn`), and the next diagnosis starts from the log
  instead of from source archaeology.
- **The side-question lease is single-use per turn.** A retry with the same token is refused, not
  served, so a retry means the next turn plus an attempt counter in the state file (cap it at 2–3,
  otherwise a broken lease costs a full-context call on every turn).
- **Batched tool calls hide their real name, and their `arguments` may already be a dict.** A
  deferred invoker (`tool_call` carrying `{"calls": [{"name": …, "arguments": {…}}]}`) reports the
  wrapper's name, so a transcript scan counts `tool_call ×26` and misses the file key or path
  inside. Dig one level (`calls[0].name`, `calls[0].arguments`) and accept that inner `arguments`
  arrives as a parsed dict as often as a JSON string.
- **`"error": null` is not an error.** A substring check over tool results flags successful calls,
  and the note then claims a failure that never happened. Parse the payload and test truthiness
  (`error`, `is_error`, any entry of `results`), with a prefix check only as the plain-text
  fallback.
- **Section headings come back in three shapes.** A model asked for `## Summary` also answers with
  `**Summary**` or `Summary: …` on one line, and a parser that only matches `#` throws the whole
  reply away. Normalise bold-only lines to headings, accept `Key: value` lines, and treat an
  unknown heading as the end of the previous section.
- **The note must not restate the opening request twice.** The live context already carries the
  first turn and the ledger repeats it, so a prompt that does not say "the ledger supplements the
  conversation" gets a `Summary` that opens by quoting the first request, spending a third of its
  budget on itself.
- **Provenance comments stack.** Every writer that prepends `<!-- … -->` compounds it; strip
  leading comments before writing.
- **`from . import cli` at package import plus `from . import <main> ` inside `cli.run`** breaks
  the cycle — import the package lazily inside the function.
- **Command names are global, and `hermes plugins validate` will not tell you.** `register_command`
  refuses a name a built-in already owns (`handoff`, `context`, `goal`, `save`, `memory`, …) with
  one loader line on stderr and no failure — validation still passes, because it registers in
  isolation without the built-in table. Confirm what the loader really kept by asking the live
  manager:

  ```python
  from hermes_cli.plugins import get_plugin_manager
  from hermes_cli.plugins_activation import activation_summaries
  pm = get_plugin_manager(); pm.discover_and_load(force=True)
  print([s for s in activation_summaries(pm) if s.get('key') == '<plugin>'])
  # {'activated_now': {'gateway_commands': ['note'], 'hooks': ['post_llm_call']}, …}
  ```

  A stub-`ctx` registration test proves the handler works, not that the name survived.
- **Check three tables before proposing a command name, and check them as a set.** A name can be
  free in the built-in table and still be wrong:

  1. Built-in slash commands: `grep -o 'CommandDef("[a-z0-9_-]*"' hermes_cli/commands.py`, or the
     generated list in `references/slash-commands.md`.
  2. `hermes` subcommands: the module names under `hermes_cli/subcommands/`. A bare
     `hermes <word>` that is not one of them is not an error — the parser treats the first
     positional as a one-shot prompt, so `hermes continue` quietly sends the word to the model
     while `-c/--continue` is the actual resume flag.
  3. Semantic neighbours the loader cannot see: `-c/--continue`, `/resume`, `/retry`, and the bare
     control verbs `/goal` accepts (`continue`, `resume`, `pause`). A free name that already means
     something else in the product reads as a lie about what the command does.

  Run every candidate through the real resolver, not a list copied from a doc:
  `from hermes_cli.commands import resolve_command, retired_command` — a name passes only when both
  return falsy. Retired built-ins count as taken (`snapshot`, `snap`), and `register_command` only
  logs a warning and returns, so a plugin with one bad name ends up with no command at all. Verify
  after the rename: `plugins.get_plugin_commands()` in a fresh process and `gateway_commands` in the
  reload report.
- **Present naming options as a shortlist, one line each.** Five candidates max, each as
  `/<name> → <name>.md` with one clause on the trade-off, your pick named first, and a closing
  offer to do the rename. When the user asks for "another list", change the metaphor register
  (mechanical, military, navigational, botanical, editorial) instead of reshuffling synonyms of the
  cluster you just showed; more of the same word family is what "no me convence" means.
- **A rename touches more than the command.** Plugin directory, `plugin.yaml` name and version,
  the command string in `register()`, README, artifact and state paths (`~/.hermes/<name>.md`,
  `<name>-state.json`), the dotfiles symlink, and a gateway plugin reload so the catalog serves the
  new name. List them alongside the options so the user can weigh the cost of choosing.
- **A renamed plugin starts un-granted and un-enabled.** The consent record is keyed by plugin id,
  so after `git mv`/`ln -sfn`: `hermes config set plugins.enabled '["<new>"]'`,
  `hermes config set plugins.entries.<new>.granted_capabilities '["llm.side_question"]'`, then
  `hermes config unset plugins.entries.<old>`. The config file is security-sensitive: the generic
  file tools refuse to touch `~/.hermes/config.yaml`, `hermes config set` is the supported path.
- **Move the artifact and state files by hand** (`mv ~/.hermes/<old>.md ~/.hermes/<new>.md`); there
  is no migration code, and leaving them behind silently reads as an empty note. Keep the old
  provenance markers (`<!-- session handoff ... -->`) in `_SYNTHETIC_MARKS` next to the new ones,
  or the note's own header comes back as transcript prose on the next rewrite.
- **Prove which module the gateway is running** after the reload: a fresh process importing
  `hermes_cli.plugins` and calling `get_plugin_command_handler('note').__module__` must report the
  new package (`hermes_plugins.<new>`), and that module's `note_path()` the new file — a successful
  `reload_running_gateway()` call alone does not show it.
- **A plugin cannot grant itself a capability**, and a plugin whose only path needs one looks
  dead when consent is missing.
- **`error: not_found` on `--resume` is a missing creation receipt, not a missing row.** The row
  shows in `hermes sessions list` and `SessionDB.get_session` finds it; the owner's `authorize()`
  refuses the attach. Check the path that created the session before touching ids or profiles.
- **Long work in `pre_tool_call`** fails the tool on timeout; observe in `post_tool_call`
  instead.

## Patterns that actually deliver "new chat with the old context"

- **Rolling handoff section** (no command, no shell): the plugin keeps a summary file and
  registers it as a system prompt section; every `/new` starts already carrying it. Cheapest and
  the most robust.
- **Two commands, two jobs**: the slash handler composes the artifact (model rewrite, in place,
  never a session), the CLI subcommand transports it (`session.create`, seed, delete old, `exec
  --resume`). Mixing them is what users reject: a trigger that silently opens a chat, or a rotation
  that silently rewrites the text they just approved. A slash handler runs synchronously on the
  owner's event loop, so it cannot await `connect_gateway`/`session.create` at all.
- **CLI subcommand + `exec`**: `register_cli_command` mints through `session.create`, seeds the
  note, purges the old session, then `exec hermes --resume <id>`. The only variant that lands the
  user in the new chat in one step; the delete is guarded, so a still-live old session is
  reported as kept rather than lost.
