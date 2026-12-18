# WCAG 2.2 AA checklist for UI delivery

Level A and AA success criteria that a product UI can actually fail, each with how to test it and the usual failure. New in 2.2: 2.4.11, 2.5.7, 2.5.8, 3.2.6, 3.3.7, 3.3.8. Note: 4.1.1 Parsing was removed in 2.2; 2.4.13 Focus Appearance and 3.3.9 are AAA.

## Perceivable

| SC | Requirement | How to test | Typical failure |
| --- | --- | --- | --- |
| 1.1.1 (A) | Non-text content has a text alternative | Inspect alt text; decorative images `alt=""` | Missing alt, filename alt, icon button unnamed |
| 1.3.1 (A) | Info and relationships programmatic | Headings, lists, tables, fieldsets match visually | Fake headings via bold text; layout tables |
| 1.3.5 (AA) | Input purpose programmatically identified | Check `autocomplete` on user fields | Email/name/tel fields without tokens |
| 1.4.1 (A) | Colour is not the only visual means | Grayscale or CVD emulation | Error shown only by red border |
| 1.4.3 (AA) | Text contrast 4.5:1; large 3:1 | Measure tokens and composited backgrounds | Muted grey text at 3.2:1; text over photos |
| 1.4.4 (AA) | Text resizes to 200% without loss | Zoom text only to 200% | Fixed-height buttons clipping labels |
| 1.4.10 (AA) | Reflow at 320 CSS px width | 1280px viewport at 400% zoom | Fixed grids causing horizontal scroll |
| 1.4.11 (AA) | Non-text contrast 3:1 for controls and states | Check borders, icons, focus rings, toggle states | Light grey input border at 1.5:1 |
| 1.4.12 (AA) | Text spacing overrides do not clip | Apply spacing bookmarklet values | Fixed heights; overflow hidden on headings |
| 1.4.13 (AA) | Hover/focus content dismissible, hoverable, persistent | Esc closes; pointer can enter it | Tooltip vanishes when pointer moves to it |

## Operable

| SC | Requirement | How to test | Typical failure |
| --- | --- | --- | --- |
| 2.1.1 (A) | All functionality via keyboard | Unplug the mouse; Tab/Shift+Tab/Enter/Esc | Div click handlers with no key support |
| 2.1.2 (A) | No keyboard trap | Tab out of every widget | Modal without Esc or close button |
| 2.2.2 (A) | Moving content > 5s can be paused | Watch autoplay, tickers, toasts | Carousel with no pause control |
| 2.3.1 (A) | No flashing above 3 per second | Inspect animations and video | Strobing success animation |
| 2.4.3 (A) | Focus order preserves meaning | Tab through menus, modals, forms | CSS `order` reversing focus order |
| 2.4.6 (AA) | Headings and labels describe topic/purpose | Read heading outline | Generic "Details" labels; skipped levels |
| 2.4.7 (AA) | Focus visible | Keyboard focus on every control | `outline: none` with no replacement |
| 2.4.11 (AA) | Focus not entirely obscured | Focus controls under sticky bars | Sticky header covers focused input |
| 2.5.3 (A) | Accessible name contains visible label | Voice input / name inspection | `aria-label="Close"` over visible "Dismiss" |
| 2.5.7 (AA) | Dragging has a single-pointer alternative | Try reorder/slider with clicks | Drag-only sortable list |
| 2.5.8 (AA) | Targets >= 24x24 CSS px or spaced | Measure small icon buttons | 16px close icons 4px apart |

## Understandable

| SC | Requirement | How to test | Typical failure |
| --- | --- | --- | --- |
| 3.1.1 (A) | Page language set | Check `<html lang>` | Missing or wrong lang |
| 3.2.3 (AA) | Consistent navigation order | Compare pages | Nav reshuffles per section |
| 3.2.4 (AA) | Same function, same label | Compare buttons across screens | "Save" vs "Guardar" vs "Apply" |
| 3.2.6 (A) | Help appears in same relative order | Compare pages with help mechanisms | Help links jumping position |
| 3.3.1 (A) | Errors identified in text | Submit invalid form | Blank resubmission, icon-only error |
| 3.3.2 (A) | Labels or instructions provided | Read the form cold | Placeholder-only labels |
| 3.3.3 (AA) | Error correction suggested | Read each error message | "Invalid input" with no fix |
| 3.3.4 (AA) | Error prevention for legal/financial/data | Submit, review, confirm, undo | No review step before payment |
| 3.3.7 (A) | No re-entry of the same data | Multi-step flow | Re-typing email on step 3 |
| 3.3.8 (AA) | Accessible authentication | Log in with password manager and paste | Puzzle CAPTCHA; paste blocked in OTP |

## Robust

| SC | Requirement | How to test | Typical failure |
| --- | --- | --- | --- |
| 4.1.2 (A) | Name, role, value for all controls | Accessibility tree inspection | Custom switch with no role or state |
| 4.1.3 (AA) | Status messages announced without focus | Trigger toast/validation | Live update silent to screen readers |

## New in 2.2 at a glance

- 2.4.11 Focus Not Obscured (Minimum) (AA); 2.4.12 Enhanced (AAA).
- 2.4.13 Focus Appearance (AAA): 2px perimeter and 3:1 change.
- 2.5.7 Dragging Movements (AA): single-pointer alternative.
- 2.5.8 Target Size (Minimum) (AA): 24x24 px with five exceptions (spacing, equivalent, inline, user-agent, essential); 2.5.5 Enhanced is 44x44 (AAA).
- 2.5.8 does not require 44px; do not fail AA on the enhanced target.
- 3.2.6 Consistent Help (A); 3.3.7 Redundant Entry (A); 3.3.8 Accessible Authentication (Minimum) (AA); 3.3.9 Enhanced (AAA).

## Method coverage

- Automated (axe-core, Lighthouse, Pa11y, `scripts/form_audit.py`): fast, catches maybe a third of real issues, never proves conformance.
- Manual keyboard pass: the only reliable check for 2.1.1, 2.1.2, 2.4.3, 2.4.7, 2.4.11, 2.5.7.
- Screen reader smoke test on the main flow (NVDA with Firefox/Chrome, VoiceOver with Safari, Orca with Firefox on Linux): names, roles, states, errors, live regions.
- Visual checks at 200% text, 400% zoom, high-contrast/forced colors, both themes.

## Sources

- WCAG 2.2 Recommendation: https://www.w3.org/TR/WCAG22/
- What's New in WCAG 2.2: https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/
- Understanding documents: https://www.w3.org/WAI/WCAG22/Understanding/
