# Interaction

A screen is a state machine. Most "design" problems are missing states, not missing
polish.

## State matrix

Every interactive element needs these states defined before it ships:

| State | Requirement |
|-------|-------------|
| Default | Resting appearance; primary action distinguishable |
| Hover | Pointer-only affordance, subtle (surface shift, not color replacement) |
| Focus | Visible ring, 2px + 2px offset, identical across the product |
| Active/pressed | Confirms the press before the result arrives |
| Disabled | Legible label (≥ 3:1) plus a reason available near it |
| Loading | In-place indicator; label becomes progress, size does not jump |
| Error | Field or component carries the message, not a banner far away |
| Success | Confirmation tied to what changed |
| Empty | Explains what would be here and the action to create it |
| Read-only / locked | Visually distinct from disabled; says why |

A control with no focus state is not finished. A list with no empty state is not finished.

## Feedback timing

| Duration | Response |
|----------|----------|
| < 100 ms | Perceived as instant. Show nothing extra. |
| 100 ms – 1 s | Immediate in-place indicator (button spinner, optimistic update) |
| 1 – 10 s | Skeleton or progress with the operation named |
| > 10 s | Progress, elapsed time, keep-working-in-background, cancel path |

Rules:
- Never show a spinner for a 50 ms operation; it makes the app feel slower.
- Never block the whole UI for a local action. Scope the feedback to the thing that changed.
- Optimistic UI only where rollback is invisible or impossible to get wrong.
- Announce asynchronous completion (`aria-live="polite"`), visually and for screen readers.

## Forms

- Label above the field, persistent, clickable, tied with `for`/`id`. Placeholder is
  supplementary, never the label.
- One column. Multi-column forms break reading order and tab order.
- Validate on blur, re-validate on input after the first error. Never validate on every
  keystroke from the first character.
- Error text near the field, in the product's language, with the fix: "Card number must be
  16 digits — you entered 14".
- Required fields marked explicitly, or state "all fields required" once. Asterisks with no
  legend are noise.
- Autocomplete: set `autocomplete`, `inputmode`, `type` correctly. It is the single biggest
  mobile conversion win.
- Preserve input on error. Never clear a form because submission failed.
- Long forms: group into steps of 3–7 fields, show progress, allow going back without loss.
- Do not ask twice: prefill what is known (WCAG 3.3.7 Redundant Entry).

## Navigation

- The current location is always visible (active state, breadcrumb, page title).
- Back must be predictable; deep links must resolve to the same state.
- Mobile primary nav: 3–5 destinations, labels + icons, thumb-reachable.
- Destructive or rare destinations never sit next to frequent ones.
- Settings and account live in a predictable place, not in a random header menu.
- Search is a destination or an overlay, but the query is preserved and shareable.

## Lists and tables

- Sort, filter and page state belong in the URL when the view is shareable.
- Columns: align numbers right, text left, use tabular numerals, never centre-align cells.
- Truncate with a tooltip or expand, never by silently cutting meaning.
- Row actions: a visible primary action plus an overflow menu; not eleven icons.
- Bulk actions appear only when something is selected, and say how many.
- Selection must survive pagination or be cleared explicitly — never silently lost.
- Empty results after filtering need a distinct state from "no data yet", with a clear-filters
  action.

## Destructive actions

1. Reversible? Use undo (toast with a 5–10 s window) and skip the dialog.
2. Irreversible? Confirm, name the object, describe the consequence, focus the safe option.
3. Type-to-confirm only for high-blast-radius actions (delete a workspace, purge data).
4. Never autofocus the destructive button. Never make the destructive action the accent
   color on the whole screen.

## Overlays

- Modal: one at a time, blocks background, Escape closes, focus trapped, focus restored.
- Drawer/sheet: for contextual detail or a sub-flow; same keyboard rules as modal.
- Popover/tooltip: non-interactive unless it is explicitly a menu; dismiss on Escape and
  on outside click; never required to complete a task.
- Never stack modal on modal. Never hide the only copy of information in a hover.

## Motion

- Purpose: explain a change (where it came from, where it went), confirm an action, direct
  attention. If it does none of these, delete it.
- Durations: 120–180 ms micro (hover, checkbox), 200–300 ms transitions (expand, panel),
  300–400 ms page/route changes.
- Easing: `ease-out` entering, `ease-in` leaving, `cubic-bezier(0.2, 0, 0, 1)` for standard
  motion. Linear only for continuous progress.
- Animate `transform` and `opacity`. Animating `width`, `height`, `top`, `left`, `box-shadow`
  triggers layout or paint and janks on weak hardware.
- Respect `prefers-reduced-motion: reduce`: disable parallax, autoplay, large movements;
  keep instant state changes. Content must never arrive only via animation.
- No infinite decorative animation in a work surface. It competes with the task and costs
  battery.

## Responsive and multi-input

- Breakpoints from content, not devices. Test at 320, 768, 1024, 1440, and at 200% zoom.
- Touch targets ≥ 44×44 px on touch surfaces; hover affordances need a touch equivalent.
- Hover-only information is unavailable on touch: duplicate it or make it tappable.
- Keyboard is a first-class input: logical tab order, no traps, shortcuts documented and
  remappable.
- Safe areas and virtual keyboards: never place primary actions where the keyboard covers
  them.

## Internationalization

- Never bake text into images. Allow 30–40% width growth for translated labels.
- No text inside fixed-width buttons that cannot wrap or truncate gracefully.
- RTL: mirror layout, icons with direction, and progress; do not mirror brand marks.
  Numbers stay LTR inside RTL text.
- Dates, numbers and currency follow locale, not the developer's machine.
- Pluralization and gender are code problems: use the platform's message format, not
  string concatenation.

## Performance is UX

- Layout shift (CLS) reads as "broken": reserve space for images, ads, fonts and async
  blocks.
- Interaction latency (INP): keep the main thread free; a 300 ms lag on a click is felt as
  a defect.
- Fonts: `font-display: swap` plus a metrics-compatible fallback to avoid reflow.
- Perceived speed beats raw speed: show structure early, fill it in.
