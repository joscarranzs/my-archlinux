# handoff

A rolling summary of the session that survives `/new`, plus two ways to rotate into a fresh
chat that starts with it.

## What it does

| When | What |
|---|---|
| first turn, then every `HANDOFF_EVERY_TURNS` turns (default 3) | asks the session's own model, through the `post_llm_call` lease, to rewrite `~/.hermes/handoff.md` from the whole conversation; a failed attempt leaves the note as it was and is retried on the next turn (up to 3 times) |
| session end | keeps the note exactly as the model last wrote it — no transcript digest is ever written |
| every new session | `~/.hermes/handoff.md` is injected as a system prompt section (max 4000 chars) |
| `/rotate [title]` | rewrites the note now and points at `/new`, which starts with it |
| `hermes rotate [title]` | mints a session through the gateway with the note as its first message, deletes the old one and re-execs into it |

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
`handoff-state.json` records the session the note came from (`note_session`) and the failed
attempts (`note_attempts`).

Nothing else is touched: not the running transcript, not the model, not the current prompt.

## Commands

```bash
hermes rotate                 # rotate, delete the old session, open the new chat
hermes rotate "topic"         # same, with a title
hermes rotate --no-delete     # keep the old session
hermes rotate --no-exec       # create it and print the resume command instead of opening
```

In-session: `/rotate [title]` refreshes the note and tells you to open `/new`; a slash command
cannot switch the live session, only the process can. If minting fails (no gateway to serve
`session.create`), `hermes rotate` opens a plain new chat: the note still rides in its system
prompt.

### Already rotated?

`hermes rotate --no-exec` leaves the new session pending in `handoff-state.json`. If you then
run `hermes rotate` before entering it, the command reuses that session instead of seeding a
second one — the pending mark is dropped after 30 minutes (`HANDOFF_PENDING_TTL_MINUTES`) or as
soon as the session gets a message of its own.

## Files

- `~/.hermes/handoff.md` — the note. Editable by hand; the next rewrite wins unless the file
  starts with `<!-- manual -->`, which makes every automatic rewrite skip it.
- `~/.hermes/handoff-state.json` — last session id, cwd, model, turn counter.

## Settings

- `HANDOFF_EVERY_TURNS` (default 3) — how often the model rewrite runs.
- `HANDOFF_SUMMARY_TIMEOUT` (default 30 s) — the side-question timeout; a whole-session summary
  needs more than a tail rewrite did.

## Requirements

- Capability `llm.side_question`, granted: `hermes plugins capabilities handoff` shows the state.
  Without it no note is ever written and the last model note keeps riding in the new session's
  prompt; `on_session_end` logs a warning when a session ends without one.
- Sessions are minted through the running gateway (`session.create`): a row written straight
  into `hermes_state.SessionDB` has no creation receipt and `hermes --resume <id>` answers
  `not_found`. The store keeps every DB call in `store.py`.
