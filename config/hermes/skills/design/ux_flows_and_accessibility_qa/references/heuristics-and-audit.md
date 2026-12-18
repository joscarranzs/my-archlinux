# Heuristics, manual audits and reporting

Companion to the WCAG checklist: how to run the manual passes and what to report. Sources: Nielsen's ten usability heuristics (NN/G, reviewed 2024), WAI-ARIA APG keyboard practices, MDN.

## Nielsen's ten heuristics as audit prompts

| # | Heuristic | What to look for |
| --- | --- | --- |
| 1 | Visibility of system status | Loading, saving, selection and upload states visible within 1s; nothing silent |
| 2 | Match with the real world | Plain words, no internal jargon, natural order of steps |
| 3 | User control and freedom | Cancel, back, undo, Esc closes; data preserved on exit |
| 4 | Consistency and standards | Same labels and placement; platform conventions respected |
| 5 | Error prevention | Confirmation or constraint before destructive or costly actions |
| 6 | Recognition rather than recall | Options visible; no need to remember data from a previous screen |
| 7 | Flexibility and efficiency | Shortcuts for experts (search, keyboard, bulk) without blocking novices |
| 8 | Aesthetic and minimalist design | No noise, no duplicate actions; content-first screens |
| 9 | Help users recover from errors | Specific message, nearest input, fix suggested, original input kept |
| 10 | Help and documentation | Contextual help in the same relative place on every page |

## Keyboard audit script

1. Start at the address bar and press Tab through the whole flow. Focus order follows reading order; nothing skipped.
2. Every focus stop shows a visible ring of at least 2px with 3:1 contrast; sticky headers never cover it.
3. Buttons and links activate with Enter; checkboxes, radios, switches and menus with Space; composite widgets (tabs, listbox, menu, grid) with arrows.
4. Esc closes dialogs, menus and popovers; focus returns to the opener.
5. Modals trap focus inside while open; Shift+Tab wraps; the page behind is inert.
6. No keyboard traps (2.1.2); skip link reaches main content first.
7. No positive `tabindex`; custom widgets follow the APG pattern for their role.

## Screen reader and semantics pass

- Landmarks present (`header`, `nav`, `main`, `footer`) and one `h1`; heading outline reads like a table of contents.
- Accessible name of every control matches its visible label (2.5.3); icon-only buttons named; decorative icons hidden.
- Forms: label associated, hint and error in the description, required state exposed, error summary announced.
- Dynamic updates: status messages in `role="status"` or `aria-live="polite"`; alerts in `role="alert"`; `aria-expanded`/`aria-controls` track open state.
- Tables: `<th scope>`, caption or nearby heading; no layout tables.
- Native first: `<button>`, `<a href>`, `<dialog>`, `<details>`, `<input type>` before ARIA; every ARIA role has its required states.
- Hidden content: `display: none` or `hidden` removes from AT; `aria-hidden` never wraps focusable elements.

## Visual and motion passes

- Contrast: text 4.5:1, large and non-text 3:1 in both themes; text over images measured at the brightest pixel; do not round ratios.
- 200% text only and 400% zoom at 1280px: no clipping, no overlap, no two-dimensional scroll except tables/maps/media.
- Text spacing bookmarklet values: line-height 1.5, paragraph 2em, letter-spacing 0.12em, word-spacing 0.16em.
- Forced colors: Windows High Contrast or Firefox `browser.display.document_color_use`; controls keep borders and focus.
- Reduced motion: OS switch on, reload, exercise dialogs, toasts, carousels; nothing moves except short opacity changes; any auto motion >5s has pause/stop/hide.
- Target size: sample icon buttons, pagination, close buttons; 24x24 or a spacing exception.

## Tooling

| Tool | Use | Limit |
| --- | --- | --- |
| axe-core CLI (`npx @axe-core/cli URL`) | Fast rule sweep in CI | Covers part of WCAG only |
| Playwright + @axe-core/playwright | Per-state scans in tests | Needs explicit state setup |
| Lighthouse accessibility | Smoke score | Score is not conformance |
| Pa11y | Batch page checks | Same automated ceiling |
| `scripts/form_audit.py` | Label/name/autocomplete/tabindex scan | Static HTML only |
| Contrast checker / `design_foundations_and_tokens` script | Token pairs | Cannot judge images or gradients |
| NVDA, VoiceOver, Orca | Real AT smoke test | Requires a person listening |

Record tool name and version in the report; re-run the same tool after fixes.

## Severity model

- Blocker: prevents a task for a group of users (keyboard trap, unlabelled field, contrast below threshold on body text, no error message).
- Major: task is possible but error-prone (missing focus ring, no error suggestion, target too small, motion not reducible).
- Minor: friction or polish (inconsistent label case, noisy toast, redundant field description).

Every finding carries: screen and step, what happened, WCAG SC or heuristic, severity, evidence (screenshot, DOM snippet, tool line), suggested fix, retest result.

## Sources

- Ten usability heuristics: https://www.nngroup.com/articles/ten-usability-heuristics/
- ARIA Authoring Practices keyboard interface: https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/
- MDN prefers-reduced-motion: https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion
