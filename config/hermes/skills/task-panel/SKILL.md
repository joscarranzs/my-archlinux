---
name: task-panel
description: "Use when filing or splitting Task panel cards."
version: 1.0.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [kanban, tasks, workflow, automatic]
    category: system
    related_skills: [session-context, dotfiles-release]
---

# Working the Task panel

## When to Use

- The work in front of you produces a durable item he must see, approve or do
  later, and you are not doing it in this same turn.
- A proposal you cannot execute without his say-so.
- Something real you found mid-task that is out of scope for the current turn.
- **Without being asked.** Filing is a judgement call you make from context; the
  only thing you owe him is the notice at the end.

## Where cards come from

Three sources, and only these:

1. **Loose ends of a chat.** Something discussed and left undone: a "lo vemos
   luego", a decision deferred, a fix parked because it needed his call. If it
   needs *his* action or approval it is a card; if it is *my* next step inside a
   workflow I am still running, it is a `session-context` pending. One item, one
   home, never both.
2. **New problems.** A bug, a regression or a gap found while doing something
   else. If I am not fixing it in this turn it becomes a card, with the evidence
   in the body — the error line, the path, the failing command — so nobody has to
   rediscover it.
3. **His proposals.** "Deberíamos hacer X" / "podríamos montar Y" is a request to
   plan, not to file one giant card. Split it first (see **Splitting a
   proposal**), then file the first concrete step now and keep the rest for when
   it advances.

### The scope boundary

Everything filed here is his machine and his working environment: the desktop
(Hyprland, Quickshell, GTK, kitty), `~/.dotfiles`, `~/.hermes` (plugins, hooks,
skills, context store, cron), scripts, theme and palettes, wallpapers, network,
lock, and the rituals that ship them.

Nothing else. University deliverables, other people's projects, third-party repos
and general programming questions never become cards. The check is one question:
*would this land in `~/.dotfiles`, `~/.hermes` or the running desktop?* If not, it
is not a card — say it in prose and move on.

## The board

The `task_intake` tool (plugin `task-intake`, board `~/.hermes/kanban.db`, panel
`config/quickshell/kanban`) has two verbs:

| Verb | What it does |
|---|---|
| `action=open` | one line per new/in-progress card: `id status assignee C# P# title`. `lane` = new / progress / all, `with_body` adds the preview. |
| `action=file` | scores the card against every open card, then writes it. |

**Category axis** (the panel's own `categoryNames`):

| | |
|---|---|
| C1 | urgent |
| C2 | important |
| C3 | necessary |
| C4 | optional |
| omitted | C0, unclassified |

**Priority** is a rank *inside* the category, 1–9, and it is **unique among open
cards**: filing P3 while another open card holds P3 returns
`ERROR priority P3 already in use by t_…`. That is not a bug to work around —
read the open list, pick a free rank, or reprioritize the holder first.

`title` ≤ 80 chars, `body` ≤ 200 (the panel's creator caps). Omit `assignee`:
that is what leaves the card **pending his approval**, which is the whole point.
Setting `assignee` dispatches an agent run.

## The ritual

1. **`action=open` first, always.** One line per card, and the only way to know
   what already exists. Skipping this is how the same job gets filed twice.
2. **`action=file`** with a title that names the outcome, a body that says what
   has to change and how to know it is done, the category and the rank.
3. **Read the verdict:**
   - `CREATED <id>` → go to step 4.
   - `DUPLICATE <id>` → nothing was written. Tell him it is already filed, and
     close the loop. Do not send the notice.
   - `CANDIDATES` → judge intent yourself. Same job → do not create, point at
     the existing card. Different job → re-call with `force=true`.
4. **Notify, always, verbatim:**

   > Se ha establecido una tarea pendiente, por favor revisa y aprueba.

   Its own line, after the card exists — never before, never if the call
   returned an `ERROR`, and never translated. That sentence is the entire
   contract: he asked for automatic filing and this is what he gets in return.

## Splitting a proposal

A proposal arrives as an outcome, not a plan. Decompose before filing:

- **One card = one verifiable outcome**, never an activity. "Power panel with
  shutdown/reboot/suspend" is a card; "implementar" and "probar" are not.
- **Split by artefact or by decision**, whichever changes first: a new QML
  component, a new script, a config key, a hook. Two steps that would touch the
  same file in the same sitting are one card.
- **Cap it.** Three cards per turn, six for a whole proposal. Bigger than that:
  file the first concrete step, describe the shape of the rest in prose, and file
  the next batch when the first lands.
- **Order with the rank, not with prose.** The step that has to happen first takes
  the lower number: `P1` unblocks `P2`. A card blocked on an unfiled step carries
  the blocker in its body.
- **Visibility between cards.** Once card A has an id, card B that depends on it
  says so: "after t_xxxx".
- **Category follows consequence**: C2 for the core of the proposal, C3 for what
  makes it complete, C4 for polish.
- A proposal that is one afternoon of work is one card. Splitting a single change
  into six cards is theatre, not planning.

## When NOT to file

- You are about to do it in this turn.
- An open card already covers it (that is what the dedupe is for), or a
  `session-context` pending already tracks it as *my* next step. The board is for
  work he owns or must approve; the context store is for the workflow I am still
  running. Point at it, never duplicate it in both places.
- University work, unless he explicitly asks for a card.
- Questions, definitions, brainstorming with no decision, anything reversible in
  one command.
- More than three new cards in one turn: file the most important one, mention the
  rest in prose.

## Deciding category and rank alone

- **C1** only for something broken, blocking, or at risk of losing data.
- **C2** for work he will notice if it is missing.
- **C3** for necessary but invisible.
- **C4** for taste — polish, naming, a nicer curve.
- Omit the category (C0) when the axis genuinely does not fit. Filling the field
  with a guess is worse than leaving it unclassified.
- The rank is order, not severity: the first free slot that reflects what should
  happen before what.

## Anti-patterns

- Creating a card for something outside his system: a uni deliverable, another
  repo, a question about someone else's code.
- Filing "review X" for something you already reviewed.
- Announcing the notice and not filing — or filing and not announcing.
- Assigning the card to an agent so it dispatches itself. Approval is his.
- Filing a card for every observation. A board with fourteen cards is a
  board nobody reads.
- Creating a card for work you cannot describe in 80 characters: that is a
  discussion, not a task.
