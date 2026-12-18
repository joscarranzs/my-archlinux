# Type, space, shape, elevation, icons and motion

Fixed scales so components pick a token instead of inventing a value. Sources: Material 3 typography, corner radius, elevation and motion; Carbon 2x grid; Utopia fluid type; WCAG 2.2 (1.4.4, 1.4.10, 1.4.12).

## Type scale

Material 3 baseline roles (px size / px line height). Adopt the roles and keep only the styles the product uses.

| Role | Size / line height | Typical use |
| --- | --- | --- |
| Display L / M / S | 57/64, 45/52, 36/44 | Hero numbers, rare large moments |
| Headline L / M / S | 32/40, 28/36, 24/32 | Page and section titles |
| Title L / M / S | 22/28, 16/24, 14/20 | App bar, card and list titles |
| Body L / M / S | 16/24, 14/20, 12/16 | Reading text, supporting text, captions |
| Label L / M / S | 14/20, 12/16, 11/16 | Buttons, chips, nav labels, badges |

Rules:

- Body base is 16px (1rem); never set the root font-size to a fixed px that blocks user zoom.
- Step ratio: Material 3 uses major second (1.125); marketing/display scales often use 1.25-1.333. Pick one.
- Line height 1.4-1.6 for body, 1.1-1.3 for headings, never below 1 for running text.
- Weight palette: 400/500/600/700 at most; hierarchy comes from size and space before colour.
- Prose measure around 45-75 characters per line (`max-width: 65ch`); centred text only for short blocks.
- Fluid type uses `clamp(min, preferred, max)` between ~320px and ~1240px viewports (Utopia method); keep the minimum >= 16px.
- Tables use `font-variant-numeric: tabular-nums`; headings may use `text-wrap: balance`.
- Text spacing must survive user overrides without clipping: line-height >= 1.5, paragraph spacing >= 2x size, letter-spacing >= 0.12em, word-spacing >= 0.16em (WCAG 1.4.12). Avoid fixed-height text containers.

## Spacing

- Base unit 4px. Ladder: 0, 2, 4, 8, 12, 16, 24, 32, 48, 64, 96 px as `space.0` ... `space.10` in rem.
- 8px visual rhythm: Carbon 2x grid uses an 8px mini unit with 16px padding; Material 3 spacing sits on a 4dp grid.
- Space inside a group is smaller than space between groups; section padding >= 24px; card padding 16-24px.
- Row heights: compact 32px, default 40px, comfortable 48px. One density per surface.

## Corner radii

Material 3 scale: none 0, extra-small 4, small 8, medium 12, large 16, large-increased 20, extra-large 28, extra-large-increased 32, extra-extra-large 48, full (pill).

- Typical subset: 0, 4, 8, 12, 16, full. Pills are for chips and avatars, not dense tables.
- Nested corners: inner radius = outer radius - padding; otherwise the corners look mismatched.
- Radius is a shape token, not a per-component number.

## Elevation

Material 3 levels 0-5 map to 0dp, 1dp, 3dp, 6dp, 8dp, 12dp. Defaults: level 0 flat/inline controls; 1 raised cards and elevated buttons; 2 menus, nav bars, toolbars; 3 modal dialogs, FAB, search; 4-5 transient states. Focus or hover usually raises one level.

- Dark themes: replace shadow weight with lighter surface and border.
- Keep a separate z-index ladder: base 0, dropdown 10, sticky 20, overlay 30, modal 40, toast 50, tooltip 60.
- Shadow tokens are composites (offset, blur, spread, colour, optional inset).

## Iconography

- One family and one stroke weight; 24px grid drawn at 16, 20, 24 or 32 px. Outline sets commonly use ~2px stroke at 24px.
- Decorative icons get `aria-hidden="true"`; icon-only controls need an accessible name and a tooltip; visible text beats icon-only.
- Icons inherit `currentColor`; align optically to adjacent text, not to the box.
- Hit area: at least 24x24 CSS px (WCAG 2.5.8 AA) and 44x44 recommended (2.5.5 AAA) for touch, regardless of glyph size.
- Status never rides on icon shape or colour alone; pair with text.
- Do not mix filled and outline styles in the same surface.

## Motion tokens

- Durations: 100ms micro (hover tint), 150-200ms small state, 250-300ms enter/exit, up to 400ms large transitions; interaction feedback stays under 500ms.
- Easing: standard `cubic-bezier(0.2, 0, 0, 1)`; enter decelerate `cubic-bezier(0.05, 0.7, 0.1, 1)`; exit accelerate `cubic-bezier(0.3, 0, 0.8, 0.15)` (Material 3 emphasized values).
- Animate `opacity` and `transform`; layout properties (width, height, top) cause jank.
- Reduced motion: under `prefers-reduced-motion: reduce`, drop transforms, parallax and autoplay; keep an instant or <=100ms opacity change. The full checklist lives in `layout_and_component_craft`.

## Sources

- Material 3 type scale and tokens: https://m3.material.io/styles/typography/type-scale-tokens (baseline sizes also listed in Android's Material 3 Compose guide)
- Material 3 corner radius scale: https://m3.material.io/styles/shape/corner-radius-scale
- Material 3 elevation tokens: https://m3.material.io/styles/elevation/tokens
- Carbon 2x grid: https://carbondesignsystem.com/building-blocks/foundations/2x-grid/overview
- Utopia fluid type: https://utopia.fyi/
- WCAG 1.4.12 Text Spacing: https://www.w3.org/WAI/WCAG22/Understanding/text-spacing.html
