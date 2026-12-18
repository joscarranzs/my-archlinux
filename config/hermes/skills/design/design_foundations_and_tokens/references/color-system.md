# Color system

Semantic color built in three layers, with contrast gates that can be checked by script. Sources: WCAG 2.2 (1.4.1, 1.4.3, 1.4.11, 2.4.7, 2.4.13, 1.4.13), the Radix Colors 12-step scale, and Material 3 color roles.

## Three layers

1. Primitives: raw ramps such as `neutral.50` ... `neutral.900`, `accent.500`, `danger.600`. Components never use them.
2. Semantic: role names that alias primitives, one group per theme (`semantic.light.*`, `semantic.dark.*`).
3. Component: only where a component genuinely deviates (`button.primary.bg` -> `{color.semantic.light.accent}`).

## Roles every theme needs

| Role | Purpose |
| --- | --- |
| bg.canvas | Page background |
| surface.default / raised / sunken | Cards, panels, wells |
| text.primary | Body and headings |
| text.muted | Secondary copy that must still pass 4.5:1 |
| border.subtle | Decorative separators (exempt, must not carry meaning) |
| border.strong | Input and control boundaries (needs 3:1) |
| accent.default / hover / pressed | Primary action and links |
| on-accent | Text and icons on accent fills |
| danger.* / success.* / warning.* / info.* | Feedback roles plus their on-* pair and a soft surface |
| focus.ring | Indicator against both canvas and surfaces |
| disabled.fg / disabled.bg | Inactive controls |
| scrim | Modal and media overlays |

## Contrast thresholds

| What | Minimum | WCAG |
| --- | --- | --- |
| Body text | 4.5:1 | 1.4.3 AA |
| Large text: >= 24px regular, or >= 18.66px bold (18pt / 14pt bold) | 3:1 | 1.4.3 |
| Control boundaries, state icons, meaningful graphics | 3:1 | 1.4.11 AA |
| Focus appearance | 2px perimeter and 3:1 change between states | 2.4.13 AAA |
| Disabled / inactive controls | exempt | 1.4.3, 1.4.11 |

Thresholds are strict: 4.499:1 fails 4.5:1 and 2.999:1 fails 3:1. Do not round.

## WCAG 2.x contrast math (sRGB)

- Channel c = v / 255. Linear: c / 12.92 if c <= 0.03928, else ((c + 0.055) / 1.055) ^ 2.4.
- Relative luminance L = 0.2126 R + 0.7152 G + 0.0722 B.
- Ratio = (L_light + 0.05) / (L_dark + 0.05).

The bundled `scripts/contrast_audit.py` implements this, including alpha compositing over the pair's background.

## Radix 12-step semantics

Each hue ramp assigns one job per step; reuse the mapping when building custom ramps.

| Step | Job |
| --- | --- |
| 1 | App background |
| 2 | Subtle background |
| 3 | UI element background |
| 4 | Hovered UI element background |
| 5 | Active / selected UI element background |
| 6 | Subtle borders and separators |
| 7 | UI element border and focus rings |
| 8 | Hovered UI element border |
| 9 | Solid backgrounds |
| 10 | Hovered solid backgrounds |
| 11 | Low-contrast text |
| 12 | High-contrast text |

## Dark theme rules

- Raise the canvas off pure black (~#0F1115 to #121212); keep body text off pure white (~#E8ECF1).
- Reassign roles, never invert mathematically: muted text and borders need their own dark values that pass.
- Communicate elevation with lighter surfaces plus a border; shadows barely read on dark. Material 3 deprecates the surface tint colour in favour of elevation level tokens 0-5.
- Saturated accent fills usually need a lighter tint on dark; the on-accent pair flips to near-black.
- Check surfaces and states separately in both themes; one passing theme proves nothing about the other.

## Forced colors and high contrast

- Add an `@media (forced-colors: active)` block using system colours: `Canvas`, `CanvasText`, `Highlight`, `HighlightText`, `ButtonText`, `GrayText`.
- Use `forced-color-adjust: none` only where the default repaint destroys meaning, and add borders so controls stay visible.
- Give icons and SVG `fill="currentColor"`; never rely on background-image glyphs for state. Focus rings need an `outline-color` that survives the override.

## Colour-blindness and use of colour (1.4.1)

- Never encode state by hue alone; pair with text, icon shape, underline or pattern.
- Links inside text blocks need a non-colour cue (underline) plus 3:1 contrast against surrounding text.
- Charts need direct labels or patterns, not only legend swatches.

## Alpha, scrims and images

- Composite semi-transparent roles over their real backdrop before measuring; the audit script does this when alpha is present.
- Text over photos needs a scrim whose worst-case pixel still passes; test at the brightest point of the image.
- Avoid opacity-disabled text below 3:1; that is where "looks greyed out" becomes unreadable.

## APCA status

APCA (Accessible Perceptual Contrast Algorithm) is explored in WCAG 3 drafts and shipped in some design tools. It is not a success criterion in WCAG 2.2, so compliance claims use the sRGB ratio above. APCA may be reported as an extra diagnostic only.

## Sources

- WCAG 2.2 Understanding 1.4.3 Contrast (Minimum): https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
- Understanding 1.4.11 Non-text Contrast: https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html
- Understanding 2.4.13 Focus Appearance: https://www.w3.org/WAI/WCAG22/Understanding/focus-appearance.html
- Radix Colors scale use cases: https://www.radix-ui.com/colors/docs/palette-composition/understanding-the-scale
- Material 3 elevation tokens: https://m3.material.io/styles/elevation/tokens
