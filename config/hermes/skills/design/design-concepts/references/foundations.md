# Foundations

Structural decisions that make an interface look deliberate. Everything here is
downstream of the job the screen does; none of it is a taste argument.

## Hierarchy

Hierarchy is the answer to "what do I look at first, and what next?". It is built from
four levers, in order of strength:

1. **Size** — the fastest signal. Two tiers of heading are usually enough.
2. **Weight** — 400 body, 500 emphasis, 600 headings. 700+ is a shout; use once per view.
3. **Space** — white space around an element is louder than a border. Group by proximity.
4. **Color** — primary action only. Neutrals for everything else.

Rules:
- One primary action per view. Everything else is secondary or tertiary (text button).
- Three text tones maximum: primary (near-black/near-white), secondary (~60% opacity),
  tertiary (~40%, only for non-essential metadata). Never four.
- Every screen answers: where am I, what is this, what can I do. If the answer needs a
  sentence of explanation in the UI, the layout failed.
- Sections are separated by space or a hairline, not by boxed cards inside boxed cards.

Test: blur the screen (or squint). The blurred reading order should match the intended
priority order. If a decorative element survives the blur and the main action does not,
the hierarchy is inverted.

## Spacing

Use a single scale: `4, 8, 12, 16, 24, 32, 48, 64, 96`.

- Inside a group: 4–8.
- Between related groups: 16–24.
- Between sections: 32–48.
- Page padding: 16 mobile, 24–32 tablet, 32–64 desktop, capped by a content max-width.

Proximity is a contract: if two elements are closer to each other than to their
neighbours, people read them as a unit. Broken proximity is the most common cause of
"I can't tell which label belongs to which field".

Never center-align long text. Never distribute items with `space-between` to fake
alignment; align edges to a shared grid instead.

## Typography

- Base 16px for prose, 14px for dense UI, 13px floor for anything intended to be read.
- Scale ratio: `1.125` dense product UI, `1.2` app screens, `1.25` marketing. Pick one per
  product and derive: 13, 14, 16, 18, 20, 24, 30, 36, 48.
- Line height: `1.5` body, `1.25–1.3` headings, `1.1` display. Text under 16px needs `1.5`
  minimum.
- Measure 45–75ch. Beyond that the eye loses the line start on return.
- Font pairing: two families maximum — one for UI/text, one for display/numbers. A single
  well-chosen family with three weights beats two families fighting.
- Numerals: tabular figures in tables, metrics and timers so columns do not jitter.
- Letter-spacing: negative tracking (-1% to -2%) above 32px, `0` for body, slight positive
  (2–4%) for uppercase labels under 14px.
- Avoid pure black on pure white for long prose (`#111` on `#fff` is calmer). Contrast
  stays above 4.5:1 either way.

## Color

Design in roles, never in hex. The role survives dark mode; the hex does not.

Roles: `bg`, `surface`, `surface-raised`, `border`, `border-strong`, `text`,
`text-muted`, `accent`, `accent-fg`, `danger`, `warning`, `success`, `focus`.

- Build a 9-step neutral ramp first. Most of a UI is neutral; the accent is the exception.
- Saturated color budget: one accent hue per product, plus semantic hues. A second accent
  must earn its place with a distinct meaning.
- Text on accent must be chosen by measurement, not by taste.
- Dark mode is a redesign, not an inversion:
  - surfaces get *lighter* as they elevate; in light mode they get darker or shadowed;
  - desaturate accents slightly (bright hues vibrate on dark);
  - shadows barely read on dark — use borders and a lighter surface instead;
  - avoid pure `#000` background; `#0b0d10`–`#14161a` reads better;
  - reduce large areas of saturated color, they cause halation for astigmatic users.
- Semantic colors need a non-color signal (icon, text). Red/green alone fails ~8% of men.
- Gradients and glows are decoration. They never carry state or hierarchy.

Contrast thresholds (WCAG 2.x):
- Body text 4.5:1; large text 3:1; meaningful borders/icons 3:1; decorative 1:1 is fine.
- APCA as a second opinion for text over media: Lc 90 preferred for body, Lc 75 the
  minimum for 18px/400 body text. Low Lc with high WCAG ratio usually means thin light
  text on a dark surface — increase weight, not saturation.

## Layout

- Choose breakpoints from content, not from devices: the widths where the layout breaks.
- 12-column grid for pages, 4-column for cards, single column below ~640px.
- Max content width: ~65ch for prose, 1200–1440px for app shells, full-bleed only for
  media.
- Alignment: everything aligns to something. Left edges of headings, body, inputs and
  buttons should share a line.
- Density modes: comfortable (default) and compact (tables, admin). Compact changes
  padding and line height only — never the type scale's legibility floor.
- Sticky headers steal vertical space; keep them ≤ 64px and never let them cover focus.
- Overlays (modal, drawer, popover): one modal maximum, Escape closes, background scroll
  locked, focus trapped inside, focus returns to the trigger.

## Elevation and borders

Three levels, defined once:

| Level | Light | Dark |
|-------|-------|------|
| Raised (card) | hairline border, no shadow | lighter surface, hairline border |
| Floating (dropdown, popover) | small shadow + border | lighter surface + border |
| Overlay (modal, sheet) | large soft shadow + scrim | darker scrim + border |

Border radius: one small (4–6px) for inputs and buttons, one large (12–16px) for cards and
sheets. Mixed radii read as sloppy; zero radius everywhere reads as unfinished unless the
brand says so.

Iconography: one family, one stroke weight, optical size matched to text. Icons next to
text inherit its color and baseline. Never use emoji as a UI icon.

## Tokens

Name by role and intent, not by appearance: `--text-muted`, not `--gray-500`;
`--space-3`, not `--padding-12`. Structure:

```
color.bg / surface / border / text / accent / danger
space.1..9        (4 → 96)
radius.sm / lg
font.size.… / weight.… / leading.…
motion.fast / base / slow
z.base / sticky / dropdown / overlay / toast
```

Two tiers: primitives (raw values) and semantic aliases (roles). Components consume
semantic aliases only. That is what makes a theme switch a one-file change.

Export tokens mechanically (`design-tokens` JSON, CSS custom properties, or a Tailwind
theme) instead of retyping hex values into components.
