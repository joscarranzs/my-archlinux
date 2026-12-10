# handoff

A rolling summary of the session that survives `/new`, plus two ways to rotate into a fresh
chat that starts with it.

## What it does

| When | What |
|---|---|
| every `HANDOFF_EVERY_TURNS` turns (default 5) | asks the session's own model, through the `post_llm_call` lease, to rewrite `~/.hermes/handoff.md` |
| session end | rewrites the same file from the transcript, deterministically, no model call |
| every new session | `~/.hermes/handoff.md` is injected as a system prompt section (max 4000 chars) |
| `/rotate [title]` | rewrites the note now and points at `/new`, which starts with it |
| `hermes rotate [title]` | mints a session through the gateway with the note as its first message, deletes the old one and re-execs into it |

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

- `~/.hermes/handoff.md` — the note. Editable by hand; the next rewrite wins.
- `~/.hermes/handoff-state.json` — last session id, cwd, model, turn counter.

## Settings

- `HANDOFF_EVERY_TURNS` (default 5) — how often the model rewrite runs.
- `HANDOFF_SUMMARY_TIMEOUT` (default 20 s) — the side-question timeout.

## Requirements

- Capability `llm.side_question`, granted: `hermes plugins capabilities handoff` shows the state.
  Without it the plugin keeps working with the deterministic transcript note.
- Sessions are minted through the running gateway (`session.create`): a row written straight
  into `hermes_state.SessionDB` has no creation receipt and `hermes --resume <id>` answers
  `not_found`. The store keeps every DB call in `store.py`.
