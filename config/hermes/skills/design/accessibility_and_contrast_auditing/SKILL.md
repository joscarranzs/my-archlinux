---
name: accessibility_and_contrast_auditing
description: Use when checking contrast ratios and text legibility.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Accessibility, WCAG, Contrast, Legibility]
    category: design
    requires_toolsets: [file, terminal]
---

# Accessibility and contrast auditing

Computes real WCAG contrast ratios for every text/background pair in a design or a token
file, and checks the size rules that decide which threshold applies. Math, not opinion: the
ratio is a formula, and the pass/fail is a number.

## When to Use

- "revisa el contraste", "pasa WCAG?", "esto se lee bien?"
- Before shipping any palette, landing page, or slide deck.
- A brand colour looks nice and fails at 3:1.
- Dark mode added after the light theme was designed.

## Prerequisites

- The pairs to test: (foreground, background) hexes or the token file.
- `python3` only — `scripts/contrast.py` is stdlib, no dependencies.

## How to Run

```text
/accessibility-and-contrast-auditing check tokens.json against WCAG AA
```

## Quick Reference

| Text | Minimum ratio |
|---|---|
| Normal text (< 18.66 px bold / < 24 px) | 4.5:1 (AA) |
| Large text (≥ 24 px, or ≥ 18.66 px bold) | 3:1 (AA) |
| AAA body / large | 7:1 / 4.5:1 |
| UI component boundary, focus ring, icon | 3:1 (non-text) |
| Decorative-only element | exempt |

## Procedure

1. **List the real pairs**, not all colours against all colours: every text colour on every
   background it is actually used on, hover and focus states included, disabled states
   excluded from the pass/fail (they are exempt, but must still be discernible).
2. **Convert to relative luminance** with the WCAG formula (sRGB, gamma 2.4 linearisation),
   not a naive average. `scripts/contrast.py` does it;
   `--pair '#1a1a1a' '#fafafa'` prints the ratio and the AA/AAA verdict.
3. **Apply the threshold by size and weight**, not by taste. 18.66 px bold counts as large;
   23 px regular does not.
4. **Check non-text contrast separately**: input borders, focus rings, chart lines, icon-only
   buttons need 3:1 against their adjacent colour.
5. **Never rely on colour alone** to convey state (error, selected, required): pair with an
   icon, a label, or a pattern.
6. **Test the fixed variants**: the same pair inside a card, on an image overlay, and in dark
   mode. An overlay needs a scrim to reach 4.5:1; text on photography almost never does.
7. **Record failures with the fix**: darken the text or lighten the background by the
   minimum that passes, and give the new hex. Do not darken a brand primary without saying
   it changes the brand.
8. **Re-run after the fix** and paste the numbers into the delivery.

## Pitfalls

- **Judging by eye.** #767676 on white passes AA (4.54:1) and looks "washed"; #777777 on
  #fafafa does not. The eye cannot do gamma.
- **Testing only the primary pair.** Hover, visited, focus and placeholder states are where
  shipped failures live.
- **Text over imagery** counted against the image's average colour. Use the lightest and
  darkest 10% of the area, and require a scrim.
- **Transparent backgrounds.** Composite on the final backdrop first; a 60% black panel over
  white is not black.
- **Confusing AA and AAA.** AAA is 7:1 for body: most brand palettes fail it. Say which level
  the piece targets, in the brief.
- **Fixing contrast by making text pure black** and destroying the system: adjust the
  background or use the next step in the palette.

## Verification

```text
python3 <skill_dir>/scripts/contrast.py --pair '#1a1a1a' '#fafafa'
python3 <skill_dir>/scripts/contrast.py --file tokens.json --level AA
```

Exits 0 when every required pair passes, 1 with the failing pairs and their ratios listed.
The report names the level targeted and the pairs inspected.
