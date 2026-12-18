# reopen

A rolling note of the session that survives `/new`, plus the command that reopens the work in
a fresh chat that starts with it.

## What it does

| When | What |
|---|---|
| `/scribe` | the manual trigger and the only writer: asks the session's own model, through the `side_question` lease, to rewrite `~/.hermes/reopen.md` from the whole conversation; it never opens a chat |
| `/scribe -n` | same, but the note starts from zero: the earlier note's topics (still injected in this session's prompt) are dropped instead of carried forward, for a chat that has nothing to do with the one it opened from |
| every turn (no model call) | records session id, model, cwd and turn count in `reopen-state.json`, so `hermes reopen` knows which chat it is replacing |
| every new session | `~/.hermes/reopen.md` is injected as a system prompt section (max 4000 chars), whatever its last update was |
| `hermes reopen [title]` | seeds a session through the gateway with the note as its latest version, deletes the old one and re-execs into it — no rewrite |

## The note

The model emits the five sections, in English, so the next chat reads one shape:

- `## Summary` — ≤300 chars: what the session was about and where it ended, in prose.
- `## Done` — 200–500 chars: what was actually accomplished and how it was verified.
- `## Remaining` — bullets: what is still pending, one line each, saying what blocks it.
- `## Limitations` — ≤300 chars: caveats the next session must know.
- `## References` — the paths, commands, ids and links the next session needs.

The prompt forbids quoting the user verbatim and pasting replies or tool output: the note is a
rewrite of the session, never a transcript digest.

The model reads the **whole** transcript (`store.transcript`), not the tail: a note built
from the last exchange forgets everything that came before it. The read uses the `DISPLAY`
view (`include_compacted=True`), so the rows a compaction archived are still there — the
default `ACTIVE` view would hide them and hand the note a summary of the early turns.

The model call also gets a `Session ledger` appended to the prompt: every user request in
order, read from the stored transcript, clamped so prompt + ledger stay under the lease's
4096-character limit. A compressed session's live context no longer carries the first turns;
the ledger does, so the note still covers the session from its first message.

Sessions longer than 3000 rows keep the opening turns and the recent tail (`Limitations`
says so); above 12 requests the ledger lists the first 6 and the last 10. Whatever the model
returns is clamped back onto the schema (`_fit`), so a chatty reply cannot blow the budget.

A reply that carries none of the sections is discarded and the previous note is kept;
`reopen-state.json` records the session the note came from (`note_session`) and the failed
attempts (`note_attempts`).

Nothing else is touched: not the running transcript, not the model, not the current prompt.

## Commands

```bash
hermes reopen                 # seed a new session, delete the old one, open it
hermes reopen "topic"         # same, with a title
hermes reopen --no-delete     # keep the old session
hermes reopen --no-exec       # create it and print the resume command instead of opening
```

In-session: `/scribe` rewrites the note with the model, in place — it is the only writer, so the
note changes when you ask for it and never behind your back. It does not open a chat. If minting
fails (no gateway to serve `session.create`), `hermes reopen` opens a plain new chat: the note
still rides in its system prompt.

When the work in this chat has nothing to do with the note it opened from, `/scribe -n` writes a
fresh one: the model is told to ignore the earlier note section injected into the prompt and to
drop every topic that only appeared there, and the file is replaced, never merged. `--new` and
`--fresh` are the same flag. Without it the note keeps covering the session as before.

### Already reopened?

`hermes reopen --no-exec` leaves the new session pending in `reopen-state.json`. If you then
run `hermes reopen` before entering it, the command reuses that session instead of seeding a
second one — the pending mark is dropped after 30 minutes (`REOPEN_PENDING_TTL_MINUTES`) or as
soon as the session gets a message of its own.

## Files

- `~/.hermes/reopen.md` — the note. Editable by hand; `/scribe` overwrites it unless the file
  starts with `<!-- manual -->`, which makes every rewrite skip it (and the command says so
  instead of reporting a write).
- `~/.hermes/reopen-state.json` — last session id, cwd, model, turn counter.

## Changes in 2.1

- The ledger is trimmed to fit the side-question lease (4096 chars) instead of being dropped
  whole when prompt + ledger overflow.
- Note sections are budgeted (summary 300, done 500, limitations 300; bullets clamped to 157
  chars with 600/900-char caps for Remaining/References), so `_fit` never cuts a heading.
- A manual note is reported as untouched; `write_note` returns whether it wrote.
- Session cwd comes from the public `agent.runtime_cwd.resolve_agent_cwd()` (the gateway's
  `os.getcwd()` was recorded before), with `os.getcwd()` as fallback.
- Writes go through unique temp files + `os.replace`; state-write errors inside the turn hook
  are logged, never raised into the hook chain.
- The ledger now also lists links (URLs seen in the session) next to files and failures.
- `/scribe` description is in English; manifest declares `requires_hermes: ">=1.0.0"`.

## Tests

```bash
uv run --quiet --with pytest python -m pytest config/hermes/plugins/reopen/tests -q
```

42 unit tests cover section parsing and budgets, manual-note handling, prompt/ledger budget,
`/scribe` refresh paths, pending-session reuse, `hermes reopen` CLI branches, registration and
the store helpers (with fake DB, no Hermes runtime needed).

## Settings

- `REOPEN_SUMMARY_TIMEOUT` (default 30 s) — the side-question timeout; a whole-session summary
  needs more than a tail rewrite did.

## Requirements

- Capability `llm.side_question`, granted: `hermes plugins capabilities reopen` shows the state.
  Without it `/scribe` writes nothing and the previous note keeps riding in the new session's
  prompt. The grant is stored per plugin name, so a rename from `handoff` starts un-granted;
  grant it with `hermes config set plugins.entries.reopen.granted_capabilities '[llm.side_question]'`.
- Sessions are minted through the running gateway (`session.create`): a row written straight
  into `hermes_state.SessionDB` has no creation receipt and `hermes --resume <id>` answers
  `not_found`. The store keeps every DB call in `store.py`.
- `hermes plugins validate` warns that `store.py` imports `hermes_cli.gateway_client.connect_gateway`,
  which is not on the public plugin API list; there is no public session-creation seam yet. The
  import is isolated in one function so a future public API only touches `store.py`.
