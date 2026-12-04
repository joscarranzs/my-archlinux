# Accessibility (WCAG 2.2 AA in practice)

Accessibility is not a compliance layer added at the end; it is the same work as good
hierarchy, contrast and state design, verified instead of assumed. Target WCAG 2.2 level AA.

## The criteria that actually decide most reviews

| SC | Requirement |
|----|-------------|
| 1.4.3 Contrast (Minimum) | Text 4.5:1; large text (≥ 18pt / 24px, or 14pt / 18.66px bold) 3:1 |
| 1.4.11 Non-text Contrast | UI component boundaries and meaningful graphics 3:1 against adjacent colors |
| 1.4.4 Resize Text | Text scales to 200% without loss of content or function |
| 1.4.10 Reflow | No two-dimensional scrolling at 320 CSS px width (except data tables, maps) |
| 1.4.12 Text Spacing | No loss of content when line height 1.5×, paragraph 2×, letter 0.12×, word 0.16× |
| 2.1.1 Keyboard | All functionality operable from a keyboard |
| 2.1.2 No Keyboard Trap | Focus can always leave a component |
| 2.4.3 Focus Order | Order preserves meaning and operability |
| 2.4.7 Focus Visible | A visible focus indicator exists on every focusable element |
| 2.4.11 Focus Not Obscured (Minimum, 2.2) | Focused element is not hidden behind sticky headers, banners, overlays |
| 2.5.7 Dragging Movements (2.2) | Anything draggable also has a single-pointer alternative |
| 2.5.8 Target Size (Minimum, 2.2) | Targets ≥ 24×24 CSS px, or spaced so 24px circles do not intersect |
| 3.3.1 Error Identification | Errors are described in text, not only by color or an icon |
| 3.3.2 Labels or Instructions | Every input has a label or instructions |
| 3.3.7 Redundant Entry (2.2) | Do not ask again for information already provided in the same process |
| 3.3.8 Accessible Authentication (Minimum, 2.2) | No cognitive-function-test-only login (no memorizing, no puzzle with no alternative) |
| 4.1.2 Name, Role, Value | Custom widgets expose name, role and state |
| 4.1.3 Status Messages | Non-focus-changing updates are announced (`aria-live`) |

(2.5.5 Target Size 44×44 is AAA, not AA — use it for touch anyway.)

## Keyboard model

- Tab order follows visual order. If it does not, the DOM order is wrong; fix the DOM, not
  the tabindex.
- `tabindex="-1"` for programmatic focus targets (headings, dialogs). Positive `tabindex`
  values are a defect.
- Composite widgets follow platform conventions: arrow keys inside menus, tablists, grids
  and radio groups; Enter/Space activates; Escape cancels.
- Focus restoration: closing an overlay returns focus to the element that opened it.
- Skip link to main content on pages with repeated navigation.
- Shortcuts must be remappable or disableable (2.1.4).

## ARIA discipline

1. First rule of ARIA: do not use ARIA. Use the native element (`button`, `a`, `input`,
   `select`, `dialog`) — it already carries keyboard behaviour, role and state.
2. Never put a `div` with `onclick` where a `button` belongs.
3. A clickable area needs an accessible name: visible text wins; else `aria-label`.
   `aria-label` must match the visible label when both exist (2.5.3 Label in Name).
4. Do not add roles that contradict the element (`role="button"` on a link with href).
5. State lives in ARIA only when the platform cannot express it: `aria-expanded`,
   `aria-pressed`, `aria-current`, `aria-selected`, `aria-checked`.
6. `aria-hidden="true"` on decorative icons only — never on focusable content.
7. Live regions: `polite` for async results, `assertive` for blocking errors, and render
   the container once so updates are announced.

## Images, media, text

- `alt` describes function, not appearance. Decorative → `alt=""`.
- Icons carrying meaning need a text alternative; icon + text is best.
- Video: captions; audio: transcript; autoplay never starts with sound.
- No text in images. If unavoidable, repeat it as text.
- Colour is never the only carrier of meaning (errors, status, charts, links in prose).

## Reduced motion, zoom, contrast modes

- `@media (prefers-reduced-motion: reduce)` disables non-essential motion.
- Test 200% zoom and 320px width: nothing clipped, no horizontal scroll, text reflows.
- `forced-colors: active` (Windows high contrast): do not rely on `background-image` or
  hardcoded colors for meaning; use system colors and borders.
- Dark mode: verify by measurement per surface, not by eye. Elevation inverts.

## Verification procedure (do this, do not assume)

1. **Contrast**, mechanically, for every pair:

   ```bash
   python3 scripts/contrast.py --file pairs.txt --min 4.5
   python3 scripts/contrast.py "#111827" "#ffffff" --min 4.5 --label body
   ```

   Report the measured values in the review, not an opinion.
2. **Keyboard-only pass**: unplug the mouse. Reach and operate everything, in order. Check
   focus is never hidden, never trapped, always visible.
3. **Zoom pass**: 200% browser zoom, and a 320px viewport. Check reflow.
4. **Reduced motion pass**: enable the OS setting; confirm nothing essential disappears.
5. **Screen reader smoke test**: name, role, state of every control; form errors announced;
   status messages announced. One pass with the platform's reader (Orca, NVDA, VoiceOver).
6. **Forms pass**: submit empty, submit wrong, correct it. Confirm messages are inline,
   specific and tied to the field.

## Reporting

Aim for "fixed" not "flagged". A finding without a measured value or a reproduction step is
feedback, not a defect. Use the severity rubric in `audit.md`: contrast and keyboard
failures on a primary flow are blockers, missing `aria-live` on a secondary toast is minor.
