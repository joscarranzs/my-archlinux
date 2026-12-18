# Component states

The state matrix every interactive component must cover, with the rules that keep each state operable and perceivable. Contrast figures and token names come from `design_foundations_and_tokens`.

## The eight states

| State | Trigger | Visual rule | Notes |
| --- | --- | --- | --- |
| Default | idle | token surface, border, text | Must identify the control without a label hint |
| Hover | pointer over | one step darker/lighter surface or border | Never the only affordance; no layout shift |
| Active / pressed | pointer down or key down | further darken, optional 1px translate | Feedback within 100ms |
| Focus-visible | keyboard focus | 2px solid ring, 3:1 against adjacent, offset 2px | Only `:focus-visible`; never remove without replacement |
| Disabled | unavailable | reduced contrast, `aria-disabled` or native `disabled` | Explain why; keep text legible (~3:1) |
| Loading | action in flight | spinner/skeleton in place of content, width stable, `aria-busy` | Keep the button label; block double submit |
| Error | validation failed | inline message + icon + border/text change | Text says what is wrong and how to fix it |
| Empty | no data | short explanation + one primary action | Separate from zero-search-results and load errors |

Additional states by widget: selected, checked, indeterminate, expanded/collapsed, read-only, current (navigation).

## Focus rules

- Use `:focus-visible` for the ring and keep a plain `:focus` fallback only if you target old engines.
- Ring: `outline: 2px solid var(--color-focus-ring); outline-offset: 2px;` plus `border-radius` inheritance. WCAG 2.4.13 (AAA) asks for a 2px perimeter and 3:1 change; 1.4.11 (AA) asks 3:1 against the adjacent colour.
- Never rely on `box-shadow` alone: forced-colors mode drops shadows. Prefer `outline`.
- Focus must not be entirely hidden by sticky headers, footers, cookie bars or toasts (2.4.11 AA).
- After opening a dialog, move focus into it; trap Tab inside; Esc closes; focus returns to the trigger. Native `<dialog>` with `showModal()` gives most of this for free.

## Hover, active and pointer-only content

- Hover styles go on the interactive element itself; avoid `:hover` on containers that steal clicks on touch.
- Anything revealed on hover or focus (menus, tooltips, previews) must be dismissible (Esc), hoverable (pointer can move onto it) and persistent until dismissed (WCAG 1.4.13).
- Tooltips open on focus too, not only hover; they are not a place for essential instructions.
- Active state: 1px downward translate or one darker token step. No bounce, no scale above 1.02, duration <= 100ms.

## Disabled controls

- Native `disabled` removes the control from the tab order and from the form submission; `aria-disabled="true"` keeps it focusable when discovery matters.
- Disabled text is contrast-exempt but should stay around 3:1 or better; never fade a whole button with `opacity: 0.3`.
- If a control is disabled because of a missing prerequisite, say what is missing next to it.
- Better pattern than a disabled submit: leave the button enabled and validate on submit, so keyboard and screen-reader users hear the errors (form rules live in `ux_flows_and_accessibility_qa`).

## Loading

- 0.1s: no feedback needed, show result directly. 1s: user attention stays, show a subtle busy indicator. 10s: give determinate progress and a cancel path (Nielsen's three limits).
- Button: keep the label, add a spinner before or inside it, set `aria-busy="true"`, disable pointer events but not the accessible name; restore on settle or error.
- Region: `aria-busy="true"` on the container while fetching; announce completion with `role="status"` text or `aria-live="polite"`.
- Skeletons mirror the final layout (same box sizes, same row count) to avoid shift; shimmer respects reduced motion.
- Never show a spinner indefinitely: after a timeout show an error state with a retry action.
- Spinners are `aria-hidden`; the accessible status is text.

## Error

- Message sits next to the field, in text, with an icon and the error token; colour alone never marks the error (3.3.1, 1.4.1).
- Wire it: `aria-invalid="true"`, `aria-describedby` pointing at the message id, error text present at load only when relevant.
- Wording: what failed and what to do, matching the label's vocabulary ("Enter a date in the past", not "Invalid input").
- For forms, add an error summary at the top that receives focus and links to each field.
- Error state overrides hover/focus visuals for the border but never hides the focus ring.

## Empty

- Three distinct cases: first use (nothing created yet), zero results after filtering, and load failure. Each gets different copy.
- Structure: one line saying what lives here, one line why it is empty, one primary action to resolve it. No giant illustrations that push the action below the fold.
- Zero results keeps the filter controls visible and offers a clear-filters action.
- Empty states are not errors; do not use danger colours.

## Component consistency and microinteractions

- Shared geometry: same height, padding, radius and type role for the same control size across screens.
- Buttons: primary (filled accent), secondary (outline or soft), ghost (text), destructive (danger). One primary per view; labels are verb + noun, sentence case.
- Microinteractions are feedback, not decoration: state change, copy confirmation, optimistic toggle, drag handle. Duration 100-200ms, easing from tokens, one property at a time.
- No sound, no confetti, no bouncing icons on routine actions.
- Never delay the interaction on an animation; the state commits first and the transition catches up.

## Sources

- WCAG 2.2 Focus Not Obscured: https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html
- WCAG 2.4.13 Focus Appearance: https://www.w3.org/WAI/WCAG22/Understanding/focus-appearance.html
- WCAG 1.4.13 Content on Hover or Focus: https://www.w3.org/WAI/WCAG22/Understanding/content-on-hover-or-focus.html
- WCAG 3.3.1 Error Identification: https://www.w3.org/WAI/WCAG22/Understanding/error-identification.html
- Response time limits: https://www.nngroup.com/articles/response-times-3-important-limits/
