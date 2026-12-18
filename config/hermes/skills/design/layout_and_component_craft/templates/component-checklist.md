# Component checklist

Copy per component. Mark each row PASS, FAIL or N/A with a short note; a blank row is a FAIL.

## Component

- Name and path:
- Tokens consumed (surface, text, border, radius, space, motion):
- Breakpoints reviewed: 320 / 768 / 1280

## States

| State | Implemented | Token-driven | Accessible | Note |
| --- | --- | --- | --- | --- |
| Default | | | | |
| Hover | | | | |
| Active / pressed | | | | |
| Focus-visible | | | | |
| Disabled | | | | |
| Loading | | | | |
| Error | | | | |
| Empty | | | | |

## Behaviour and markup

| Check | Pass | Note |
| --- | --- | --- |
| Native element used where one exists (button, input, dialog, details) | | |
| Accessible name present for icon-only controls | | |
| State exposed in ARIA (`aria-expanded`, `aria-pressed`, `aria-invalid`, `aria-busy`, `aria-disabled`) | | |
| Keyboard operable: Tab reaches it, Enter/Space activates, Esc dismisses, arrows within composites | | |
| Focus ring 2px, 3:1 contrast, never clipped by sticky bars | | |
| Hover/focus content dismissible, hoverable and persistent (1.4.13) | | |
| Error text adjacent, wired with `aria-describedby` and `aria-invalid` | | |
| Loading keeps width and label; announces status | | |
| Empty states distinguish first-use, zero-results and error | | |
| Targets >= 24px, touch >= 44px where practical | | |
| Colour not the only state carrier | | |
| Motion <= 300ms, opacity/transform only, reduced-motion branch present | | |

## Token compliance

| Check | Pass | Note |
| --- | --- | --- |
| No hex/rgb literals outside token source | | |
| Spacing from scale; radius from scale | | |
| One type role per text slot | | |
| Same height/padding as sibling components of the same size | | |

## Sign-off

- Reviewer and date:
- Screenshots at 320 and 1280 incl. focus state:
- Remaining issues (severity):
