# Token formats, naming, theming and build

## DTCG format

The Design Tokens Community Group publishes a platform-agnostic JSON format. The 2025.10 module is the latest published report; it is a Community Group report, not a W3C Recommendation, and the live draft labels itself preview, so pin the version your tools claim to implement.

Token properties:

| Property | Meaning |
| --- | --- |
| `$value` | The token value (string, number, object or alias `{path.to.token}`) |
| `$type` | color, dimension, fontFamily, fontWeight, number, duration, cubicBezier, strokeStyle, border, transition, shadow, gradient, typography |
| `$description` | Human note on intended use |
| `$deprecated` | `true` or an explanation string |
| `$extensions` | Tool-specific data |

- Groups are plain nested objects; `$type` on a group is inherited by descendants unless overridden.
- Aliases use braces: `"$value": "{color.primitive.neutral.900}"`. Cycles are invalid.
- Colour values in the 2025.10 draft are objects: `{"colorSpace": "srgb", "components": [0.11, 0.37, 0.75], "alpha": 1, "hex": "#1D5FBF"}`. Older tools still accept plain hex strings; the bundled script reads both.
- Composite types: typography (fontFamily, fontSize, fontWeight, letterSpacing, lineHeight), shadow (colour, offsetX, offsetY, blur, spread, inset), border (colour, width, style), transition (duration, delay, timingFunction), gradient (array of stops).
- Dimension values in the 2025.10 draft are `{"value": 16, "unit": "px"}` objects; `"16px"` strings are common in older exports. Pick what the toolchain emits and stay consistent.

## Naming

- Pattern: `<category>.<role>[.<variant>][.<state>]`, e.g. `color.semantic.light.text.muted`, `space.4`, `radius.lg`, `type.body.md`, `elevation.2`, `motion.duration.short`, `size.icon.md`.
- Primitives may carry scales or hue names (`accent.500`); semantic tokens carry roles only, never raw values or hues.
- No device or platform names in shared tokens (`desktop`, `ios`); no component names in the global layer.
- One vocabulary throughout: choose `bg` or `background`, `text` or `fg`, and never both.
- Every semantic token gets a `$description` with when to use it.

## Theming

- Keep one semantic group per theme; component tokens are shared and alias semantics. A theme only swaps aliases.
- CSS: `:root { color-scheme: light dark; }`; define default vars on `:root`, dark vars on `[data-theme="dark"]`, and map `@media (prefers-color-scheme: dark)` to the same block when no explicit switch exists.
- `light-dark()` is an alternative for simple cases; explicit blocks remain necessary for forced overrides.
- Never redefine a semantic value inside a component; add a component token if a variant truly differs.
- High-contrast handling (`@media (forced-colors: active)`) is specified in `references/color-system.md`.

## Emitting

- Generate CSS custom properties from the JSON; kebab-case dotted paths (`--color-text-primary`).
- Style Dictionary (v4+) and Terrazzo read DTCG JSON and output CSS, iOS, Android, Tailwind themes; use one if more than one platform consumes tokens.
- Without a translator, keep one small build script and a CI check that regenerated output is committed; hand-edited CSS drift is the usual failure.
- Stylelint `declaration-strict` (or a grep step) bans hex/rgb literals and raw spacing/radius px outside token files.
- Tailwind v4 `@theme` can mirror tokens into utilities; the JSON stays the source of truth.
- Versioning: bump on renames/removals, mark old names `$deprecated` with a message for one minor cycle.

## Minimal shape

```json
{
  "color": {
    "$type": "color",
    "primitive": { "neutral": { "900": { "$value": "#16191D" } } },
    "semantic": {
      "light": { "text": { "primary": { "$value": "{color.primitive.neutral.900}" } } }
    }
  }
}
```

## Sources

- DTCG Design Tokens Format Module 2025.10: https://www.designtokens.org/tr/2025.10/format/
- Style Dictionary: https://styledictionary.com/
