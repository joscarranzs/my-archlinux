---
name: design-concepts
description: Use for UI/UX design and review. Hierarchy, psychology.
version: 1.0.0
author: joscarranzs
license: MIT
platforms: [linux, macos, windows]
prerequisites:
  commands: [python3]
metadata:
  hermes:
    tags: [design, ui, ux, web, accessibility, psychology, design-system]
    related_skills: []
    category: design
    requires_toolsets: [terminal, files]
---

# Design Concepts

An interface is read before it is understood. Hierarchy, spacing and contrast decide
whether a person finds the button; color and shadow only decide whether they trust it.
Design in that order, and verify instead of asserting taste.

Scope: web pages, web apps, desktop apps and mobile interfaces. This skill gives
judgement and rules, not a component library promises.

## When to Use

- Building or restructuring a page, screen, panel or component.
- Reviewing an interface, or asked "why does this look off?".
- Choosing type, spacing, color, layout, motion or state behaviour.
- Writing a design system, tokens or a component contract.
- Diagnosing complaints like "it feels cluttered", "I can't tell what to click",
  "it looks amateur" — those are hierarchy and spacing problems, not color problems.

Do not use it for: pure backend/API work, data pipelines, or non-visual code. Do not
use it to invent branding from nothing; ask for the brand constraints first.

## Order of Operations

Fix in this order. Fixing color before hierarchy is rework.

| # | Layer | Question it answers | Reference |
|---|-------|---------------------|-----------|
| 1 | Job and audience | Who is here, what do they do, what must they not miss? | `references/audit.md` |
| 2 | Information architecture | What is on the screen, in what order, grouped how? | `references/foundations.md` |
| 3 | Hierarchy | What is loud, medium, quiet? One primary action per view. | `references/foundations.md` |
| 4 | Spacing and layout | Does proximity encode grouping? Do edges align? | `references/foundations.md` |
| 5 | Typography | Does the scale have 3–5 steps and a readable measure? | `references/foundations.md` |
| 6 | Color | Do the roles survive dark mode and 4.5:1? | `references/foundations.md` |
| 7 | States | Hover, focus, active, disabled, loading, empty, error, success. | `references/interaction.md` |
| 8 | Motion | Does movement explain change, and stop when asked? | `references/interaction.md` |
| 9 | Reasoning check | Does the layout match how people perceive and decide? | `references/psychology.md` |
| 10 | Accessibility | Keyboard, contrast, targets, labels, zoom. | `references/accessibility.md` |

## Non-Negotiables

These are gates, not style opinions. If one fails, the work is not done.

1. Body text contrast ≥ 4.5:1; large text (≥ 18pt / 24px, or 14pt / 18.66px bold) ≥ 3:1;
   UI borders and icons that carry meaning ≥ 3:1.
2. Focus visible on every interactive element, and never removed without an equally
   visible replacement. Focus must not be hidden behind sticky bars or overlays.
3. Pointer targets ≥ 24×24 CSS px (WCAG 2.2 AA); ≥ 44×44 for touch-first surfaces.
4. Every input has a persistent visible label. Placeholder is not a label.
5. Nothing conveyed by color alone. Pair it with text, icon, shape or position.
6. Feedback within 100 ms for anything under 1 s, a progress state for anything longer,
   and a way out of anything that blocks.
7. Destructive actions are reversible (undo) or confirmed with the object named.
8. `prefers-reduced-motion` respected; no parallax or autoplay loop that cannot stop.
9. One primary action per view. If everything is emphasized, nothing is.
10. No state invented ad hoc: reuse the recipe already used elsewhere in the product.

## Core Recipes

Copy these instead of tuning values by eye. Consistency reads as quality.

- Spacing scale: `4, 8, 12, 16, 24, 32, 48, 64, 96` px. Nothing between. Intra-group <
  inter-group, always (Gestalt proximity).
- Type scale: pick one ratio (`1.125` dense UI, `1.2` app, `1.25` marketing) and one
  base (16px body, 14px dense tables, 13px minimum for anything meant to be read).
- Line height: `1.5` body, `1.25–1.3` headings, `1.1` display. Never below `1.2` for prose.
- Measure: `45–75ch` per line. Wider needs a column split, not a wider font size.
- Focus ring: 2px solid accent + 2px offset, or 2px ring with a 1px contrast gap.
  Never `outline: none` alone.
- Elevation: three levels maximum (raised, floating, overlay). A border and a shadow on
  the same edge is noise; choose one.
- Disabled: keep label legible (≥ 3:1), explain why near the control. Prefer a
  conditional-enable with a reason over a dead grey button.
- Loading: < 100 ms show nothing; 100 ms–1 s spinner in place; > 1 s skeleton matching
  final layout; > 10 s progress with a cancel path.
- Toasts: 4–6 s for informational, never for errors that need action, max one stack.
- Motion: 120–180 ms micro (hover, toggle), 200–300 ms transitions, 300–400 ms page
  level. Ease-out for entering, ease-in for leaving, linear only for continuous loops.
- Error message formula: what happened, why, what to do next, next to the field.
- Destructive default: the cancel action is focused and the destructive one is not red
  by default in a dialog that names the object ("Delete 3 files").

## Anti-Patterns

| Smell | What it actually is | Fix |
|-------|--------------------|-----|
| Everything 600 weight and colored | No hierarchy | One primary, rest neutral; weight and size before color |
| Gray-on-gray text at 3:1 | Contrast failure disguised as "subtle" | Raise to 4.5:1 or make it non-essential |
| 12px body in a dense table | Readability traded for density | 13px minimum, reduce columns instead |
| Placeholder-only forms | Labels vanish on input | Persistent labels above the field |
| Modal for everything | Interruption without need | Inline expansion or a page for anything multi-step |
| Icon-only toolbar, no tooltips | Recall burden | Label + tooltip, or a menu with words |
| Uniform 32px gaps everywhere | Grouping is invisible | Vary: 4–8 inside groups, 24–48 between |
| Animating width/height/top/left | Jank and layout thrash | Transform and opacity only |
| Empty state that says "No data" | Dead end | Say what would appear and the action to create it |
| Endless confirm dialogs | Trained blindness | Undo for reversible; confirm only destructive and irreversible |

## Verification

Do not report a design as done from a description. Produce evidence.

1. Run the contrast checker on every text/background and border/background pair:

   ```bash
   python3 scripts/contrast.py "#111827" "#ffffff" "#6b7280" "#f9fafb" --label body,muted
   ```

   It prints WCAG 2.x ratios and APCA Lc values, and exits non-zero if a pair fails the
   threshold you asked for (`--min 4.5` body, `--min 3` large text or UI).
2. Walk the keyboard: Tab through the whole view, confirm order, visible focus, no trap,
   Escape closes overlays, focus returns to the trigger.
3. Zoom to 200% and to a 320px viewport: no horizontal scroll, nothing clipped, text
   reflows.
4. Toggle reduced motion and confirm no essential information depends on animation.
5. Check dark mode by role, not by inverting hex values.
6. Take a screenshot at each state (default, hover, focus, loading, empty, error) before
   claiming the states exist.

Report format and severity rubric: `references/audit.md`.

## References

- `references/foundations.md` — hierarchy, spacing, type, color, layout, tokens, density.
- `references/psychology.md` — perception, attention, memory, decision, trust, dark patterns.
- `references/interaction.md` — states, forms, navigation, feedback, motion, empty/error.
- `references/accessibility.md` — WCAG 2.2 AA in practice, keyboard and testing procedure.
- `references/audit.md` — review procedure, severity, finding template.
- `templates/design-brief.md`, `templates/ui-review.md`.
- `scripts/contrast.py` — WCAG + APCA contrast checker, batch mode included.
