---
name: session-context
description: "Use when recording session context: what to save or skip."
version: 1.0.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [context, sqlite, memory, session, workflow]
    category: system
    related_skills: [dotfiles-release, hermes-plugin-craft]
---

# Session context

## When to Use

- At the start of any working session on this machine (open or resume).
- The moment something durable ships: a commit, a merge, a config change, a
  root cause found, a decision taken.
- The moment work is left undone, blocked, or handed back to the user.
- **Without being asked.** The user should never have to say "save the context".
  If he has to ask, the habit already failed.

## The store

`context` (`~/.local/bin/context` -> `~/.dotfiles/scripts/session/context.py`)
writes `~/.hermes/session-state.db`: `sessions`, `checkpoints`, `measurements`,
`pending` (severity C1..C4). `~/.hermes/context-current` holds the active session
id. It is runtime state, never committed, never a place for prose.

```bash
context resume --last 1                    # first action of a session
context open --objective "..."             # only if nothing is open
context capture --name tests --command "..."   # runs it, stores exit code + tail
context pending add --text "..." --severity C2
context pending close <id>
context close --summary "..."              # last action before stopping
```

`capture` **runs the command** and records its real exit code and output tail.
That is the point: a resume can never repeat a number nobody verified. Never
pass `--value` for something you did not just watch come out.

## What belongs in it

Save this, unprompted:

- **Advances.** What shipped: the commit sha, the PR number and state, the file
  or script that changed, the root cause of a bug, the measurement that proved it.
- **Pendings.** Open work, blocked items, decisions waiting on the user, with the
  severity he would assign (C1 breaks something, C2 matters, C3 nice to have).
- **Proposals and decisions about his system.** Theme/palette choices, plugin or
  hook changes, wallpaper/pool conventions, script renames, release rituals —
  anything that defines how this machine and this agent work.
- **Traps.** The non-obvious thing that will bite the next session (a wrapper that
  shadows a binary, a squash that rewrites shas, a config key that must be dotted,
  a duplicated QML file that has to stay identical).
- **Verified numbers.** Test counts, byte savings, timings — captured by running
  the command, not remembered.

## What does not belong

Skip it, and say nothing about skipping:

- **University work.** Deliverables are separate artefacts; they are never system
  context. Same for coursework, PDFs and grades.
- **Casual chat.** Jokes, opinions, small talk, anything whose value ends when the
  message is read.
- **One-off questions unrelated to his machine** (a syntax question, a definition).
- **Anything trivially re-derivable.** If `git log`, one `read_file` or one
  `search_files` answers it, point at that instead of copying it here.
- **Secrets.** No tokens, keys, passwords or private file bodies — the DB is plain
  SQLite and travels in backups.
- **Other profiles' business**, and nothing about third parties.
- **Narration.** Not "the user asked me to review X and then I did Y and then Z".
  One line per fact.

## The test, in one question

> Would a session six days from now lose real work without this line?

Yes -> save it, with the sha or the command that proves it. No -> drop it. A
pending that is really a to-do for the user belongs in the Task panel, not here.

## Cadence

- **Start:** `context resume --last 1`. If nothing is open and the work is new,
  `open --objective`. If the open session's objective no longer matches the work,
  close it first — do not append to a dead session.
- **During:** capture as each thing lands, not batched at the end. A capture that
  runs the command is cheap; a summary written from memory is worthless.
- **End:** file every loose end as a pending, then `close --summary` with what
  shipped, what is open, and what the next session should do first.
- **Stale store:** prune instead of appending. Close finished pendings, and when
  the newest checkpoint predates the work in front of you, start a new session
  with a fresh objective rather than piling onto the old one.

## Failing modes to avoid

- Opening a session and never capturing: the store becomes decoration.
- Recording what you *intended* instead of what ran: a resume then lies.
- Dumping a conversation summary: it ages into noise and hides the three lines
  that mattered.
- Filing pendings nobody will ever close: check the open list before adding, and
  close what this session actually finished.
