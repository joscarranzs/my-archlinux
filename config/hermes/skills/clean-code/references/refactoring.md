# Rewriting existing code

Rewriting is not "improving while I am here". It is a controlled experiment in
which behaviour is the control group.

## 0. Preconditions

You need a way to know the behaviour did not change. In order of preference:

1. **Tests** covering the paths you touch. Run them before you start and note the
   count: `42 passed` is a baseline, "the tests exist" is a hope.
2. **Characterization tests** written first against the current code, recording
   what it actually does — including the weird parts. Existing bugs become pinned
   features; fixing them is a separate, deliberate change.
3. **A captured golden output**: run the old code on a fixed input (fixture, real
   sample, recorded response) and save the result to compare afterwards.
4. **A parallel run**: old and new executed together, outputs diffed, before the
   old path is deleted.

None of these available? Then the honest move is to say so and either add a test
first or make the smallest possible change. Do not refactor blind and call the
absence of crashes a success.

## 1. The loop

Every step satisfies all of these:

- Small enough to describe in one sentence.
- The code compiles/runs after it, and the baseline still passes.
- **One kind of move**: rename, extract, inline, move, split, delete.
- Behaviour untouched. If behaviour must change, stop: separate change.

Then commit or checkpoint, and continue.

## 2. Never mix these two in one diff

| Change | Belongs in |
| --- | --- |
| Rename, extract, move, reformat, dead-code removal | Refactor commit/PR |
| New branch, new condition, changed default, bug fix | Behaviour commit/PR |

Mixing them means the reviewer cannot see the logic change among 800 reformatted
lines, `git blame` points at the wrong commit forever, and `git bisect` on the
regression lands on a "pure refactor" that was not.

Format-only changes (whole-file reformat, import sorting, quote style) go in their
own commit, produced by the formatter, with no hand edits in the same diff.

## 3. Standard moves

- **Rename** to the name that tells the truth: LSP rename, then grep for stragglers.
- **Extract function** when a block has a nameable concept. Parameters are its
  inputs; if it needs five locals, the concept is probably a struct.
- **Inline** the wrapper that only forwards, the single-use helper, the abstract
  base class with one child.
- **Introduce guard clauses** to flatten pyramids — behaviour identical, order of
  checks preserved, because order matters for messages and side effects.
- **Replace a flag with explicit functions** or a mode type; keep call sites
  readable.
- **Move** code to the module that owns the knowledge; fix the import direction.
- **Delete** dead code, unused params and exports, in its own commit.

## 4. Big rewrites

A full rewrite is justified only when the old code cannot be fixed incrementally
(coupling so dense that every change ripples) **and** a parallel-run contract
exists: identical outputs from old and new across a real sample. Otherwise use the
**strangler**: new path behind a boundary, one caller migrated at a time, old path
deleted once it has no callers.

Big-bang rewrites without a comparison harness are how teams ship a regression they
discover from users.

## 5. Finishing

- Baseline command re-run: same pass count, same golden output, byte for byte
  unless a change was approved.
- Style gate clean (`scripts/style-check.sh`).
- The diff reads as a sequence of independent moves, not one wall.
- Scaffolding deleted: temporary golden file, parallel-run flag, `old_` prefix, the
  `// refactored` comment.
- What was left undone is written down as a pending, with the reason — not as a
  `TODO` buried in the diff.
