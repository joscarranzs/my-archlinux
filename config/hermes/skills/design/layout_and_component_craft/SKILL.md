---
name: layout_and_component_craft
description: Use when laying out screens or building UI components.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: design
    tags: [Design, Layout, Components, UI]
    related_skills: [design_foundations_and_tokens, ux_flows_and_accessibility_qa]
---

# Layout and component craft

Turns tokens into screens: grids, hierarchy, whitespace and adaptive behaviour, then covers every interaction state of each component with restrained motion. It consumes `design_foundations_and_tokens` output and leaves WCAG sign-off to `ux_flows_and_accessibility_qa`.

## When to Use

- "lay out this page", "build this component", "add hover/focus/loading/empty states"
- A screen looks flat, cramped or inconsistent across breakpoints.
- A review asks for state coverage or sober microinteractions.

Don't use for: defining palettes or scales (`design_foundations_and_tokens`); running a full WCAG audit (`ux_flows_and_accessibility_qa`).

## Prerequisites

Token source exists (CSS custom properties or platform equivalent). Python 3 stdlib for the scanner; a browser or Playwright only for state screenshots.

## How to Run

```
python3 scripts/state_scan.py path/to/styles
```

Read the reference for the step at hand and fill `templates/component-checklist.md` per component before calling it done.

## Quick Reference

| Topic | Covers | File |
| --- | --- | --- |
| Grid and hierarchy | breakpoints, columns, measure, whitespace | `references/grid-and-hierarchy.md` |
| Component states | eight states plus ARIA and validation rules | `references/component-states.md` |
| Motion | durations, easing, reduced-motion branch | `references/motion-and-microinteractions.md` |
| Sign-off | per-component checklist | `templates/component-checklist.md` |
| CSS scan | hover/focus gaps, literals, motion | `scripts/state_scan.py` |

## Procedure

1. Block out regions (header, nav, main, aside, footer) and pick 3-4 breakpoints from content, starting at 320px and ~1280px. Done when the 320px stack and the desktop columns are sketched.
2. Put a grid on it: 4 columns mobile, 8 tablet, 12 desktop, 16-24px gutters, a max content width, prose near 65ch. Follow `references/grid-and-hierarchy.md`; done when no column count is off-grid.
3. Rank hierarchy: one h1, one primary action per view, weight from size and space before colour, related items grouped tighter than separate groups. Done when a squint test still shows the main task first.
4. Size boxes from tokens and pick component geometry (height, padding, radius) from `references/component-states.md`. Done when no component introduces a new number.
5. Implement all eight states for every interactive component: default, hover, active, focus-visible, disabled, loading, error, empty. Done when `:focus-visible` draws a 2px ring that is never suppressed without a replacement.
6. Add motion from tokens only (100-300ms, opacity/transform) with a `prefers-reduced-motion` branch, per `references/motion-and-microinteractions.md`. Done when the reduced branch has zero transforms.
7. Run `scripts/state_scan.py` over the styles, clear findings, and fill `templates/component-checklist.md` at 320px, 768px and 1280px. Done when the scan exits 0.

## Pitfalls

- `outline: none` without a replacement deletes the keyboard cue (WCAG 2.4.7).
- Hover-only affordances fail 1.4.13; hover content must be dismissible, hoverable and persistent.
- Sticky headers and toasts can cover the focused control; add `scroll-padding-top` (2.4.11).
- A disabled submit hides the reason from AT users; validate on submit and show errors instead.
- Skeletons whose box differs from the loaded content cause layout shift.
- `transition: all` and animated width/height break the reduced-motion branch and cost frames.
- Icon-only buttons need an accessible name even when a tooltip exists.
- Hover states that change colour alone fail 1.4.1; add underline, weight or surface change.
- Cloning an existing product without measuring it reproduces the wrong proportions: read the live app's geometry first (nav width, whether a top bar exists, content column, scroll container, where secondary info sits) and mirror those regions before styling.

## Verification

`scripts/state_scan.py` exits 0, `templates/component-checklist.md` is filled for each new component, and a Tab/Shift+Tab/Enter/Esc pass reaches and operates every control with a visible ring at 320px and 1280px.
