# Todo panel — spec from the sheet

From `04 · Panels`: **Todo panel / 312 × 308** (light `116:2`, dark `116:26`) and
**Todo panel / new / 312 × 297** (light `116:50`, dark `116:68`). Coordinates are
the frames' own, at 100 %.

## Layout — the list (`116:2`)

| element | x | y | w × h |
|---|---|---|---|
| `TODO` | 24 | 24 | 36 × 16 |
| `4 OPEN`, right-aligned | 240 | 24 | 48 × 16 |
| hairline | 24 | 56 | 264 × 1 |
| tab `Todo 4` | 24 | 74 | 40 × 15 |
| tab `Done 14` | 96 | 74 | 47 × 15 |
| underline of the active tab | 24 | 94 | 40 × 2 |
| `CLEAR`, right-aligned | 247 | 74 | 41 × 13 |
| hairline | 24 | 102 | 264 × 1 |
| checkbox | 34 | 121 | 20 × 20 |
| title | 62 | 123 | 87 × 16 |
| tag `URGENT`, right-aligned | 218 | 121 | 60 × 20 |
| checkbox / title / tag, rows 2–4 | | 165, 209, 253 | |

Derived: pad 24; the second tab sits one measured label plus 32 px after the first,
so the row moves when the counts go from one digit to two; the underline is 20 below
the tab's top and as wide as its label; the second rule is 6 below the underline; the
first row is 19 below that rule (18 below the rule's own bottom edge); rows are a
44 pitch with a 20 px box, so the fourth ends at 273. **The card's height is solved,
not copied: 121 + (n−1)×44 + 20 + 24 = 297 for four rows.** The frame's 308 carries
11 px nothing is drawn in, and the new-task frame independently agrees on 297.
Two insets are deliberate and differ: the row is inset 10 px (box at 34, tags ending
at 278) while the header and CLEAR close on 288.

## Layout — new task (`116:50`)

| element | x | y | w × h |
|---|---|---|---|
| `NEW TASK` | 24 | 24 | 67 × 16 |
| hairline | 24 | 56 | 264 × 1 |
| `TITLE` | 24 | 68 | 36 × 16 |
| input, focused | 24 | 92 | 264 × 42 |
| placeholder / caret | 42 | 104.5 | — |
| `CATEGORY` | 24 | 150 | 70 × 16 |
| `URGENT` / `IMPORTANT` | 24 / 92 | 174 | 60 / 80 × 20 |
| `NECESSARY` / `OPTIONAL` | 24 / 113 | 202 | 81 / 71 × 20 |
| `SAVE`, disabled | 24 | 238 | 264 × 35 |

Derived: 297 = 238 + 35 + 24. TITLE is 11 below the rule, the input 8 below the
label, CATEGORY 16 below the input, the pills 8 below it, the second pill row 28
below the first, SAVE 16 below the pills. The pills are two rows of two, left-packed
with 8 px between them and each as wide as its label plus 2×7.

## Type

- `TODO`, `4 OPEN`, `TITLE`, `CATEGORY`: 11, `Inter Medium`, +1.4 tracking, muted.
- Tabs: 12, `Inter Medium`; active in ink with a 2 px underline, the other muted.
- `CLEAR`, `SAVE`: 11, `Inter Medium`, +1.3 tracking (the build uses the `tag` step,
  +1.2, because the ladder has no 1.3).
- Task titles: 13, `Inter Regular`; done ones go muted.
- Tags: 10, `Inter Medium`, +0.8; `OPTIONAL` is the outlined variant, the three
  others are a 14 % wash of their tone under a 1 px stroke of the same tone, in the
  dark frame — in the light one they are solid fills.
- Placeholder: 14, `Inter Regular`, muted.
- The id: the tail of the card's id, four characters, 10 px mono, +0.6 tracking,
  muted, right of the title and left of the pill. The sheet has no such element; it
  is there because the board allows two cards with one title, and the first thing
  that happened on the running surface was two `Test #1` rows that could not be told
  apart. While an action is in flight the same slot reads `saving` in the sans face.

## Behaviour the sheet does not draw

- **The counts are live.** `4 OPEN` is the number of cards that are not done; the tab
  labels are `Todo n` / `Done n`. Both tabs exist and `CLEAR` clears the done list.
- **The categories are `hermes kanban`'s.** `scripts/session/kanban-feed.py` owns the
  `category` column — the CLI has no `--category` on create or edit — and maps
  C1…C4 to URGENT / IMPORTANT / NECESSARY / OPTIONAL. A card with category 0 draws
  no pill rather than an invented label.
- **Order is not the helper's.** Rows sort by category, then by priority, then by
  title, so the list does not jump between polls.
- **A tick is `complete`, with a result.** `hermes kanban complete` refuses a card
  that carries no result, so the panel passes `--result "Ticked done in the todo
  panel"`. `CLEAR` archives the done cards (reversible), never purges them.
- **Done rows are read-only.** The CLI exposes no done → todo transition (`edit` has
  no `--status`, and `reopen-review` is review-only), so the Done tab has no un-tick.
- **Beyond four rows the list scrolls under the card.** The card keeps its height and
  the cursor moves the window; the sheet draws exactly four.
- **The empty state is a line, not a blank card.** `Nothing open` / `Nothing done`.
- **A press is optimistic.** The sheet's card is painted before the board hears about
  it: a tick moves the row to Done on that frame, a create inserts a card whose id
  reads `saving`, CLEAR drops the done rows. The mutation runs in its own process
  (`hermes kanban` costs 4.3 s of installer shim per call) and the board's read
  replaces the guess when the last write in the air answers, which is also what undoes
  a guess the board refused. CLEAR is refused while a write is in flight — archiving a
  card whose tick has not landed is the one race the board rejects.
- **CLEAR is a ghost pill, not the bare word the sheet draws.** On the running surface the
  word read as an ornament and was pressed as one. It now carries a hairline capsule
  (20 + 2 px, `radiusFull`, no fill, `surfaceHover` under the pointer), the same
  construction as SAVE, and its target is the capsule, not the 15 px of text.
- **It is live only when the Done list has something in it, and no other action is in
  flight.** Either way the capsule and label go `textFaint` and the hit area is inert;
  while it runs it reads `CLEARING` in ink. Being inert *without* looking inert is the
  other half of "CLEAR does nothing".
- **A refusal is logged, not drawn.** A mutation that fails leaves the list as it was,
  which is what makes it visible; there is no error state in the sheet to show.
