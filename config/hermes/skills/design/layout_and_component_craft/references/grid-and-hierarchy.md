# Grid, hierarchy and whitespace

How a screen distributes space and attention before any component is styled. Sources: Material 3 breakpoints, Carbon 2x grid, WCAG 2.2 (1.4.4, 1.4.10, 1.4.12, 2.4.11).

## Breakpoints

Pick breakpoints where the content breaks, not where a device happens to be. Material 3 defines five windows:

| Breakpoint | Width (dp / CSS px) | Typical device |
| --- | --- | --- |
| Compact | under 600 | Phone portrait |
| Medium | 600-839 | Tablet portrait, foldable |
| Expanded | 840-1199 | Tablet landscape, laptop |
| Large | 1200-1599 | Desktop |
| Extra-large | 1600+ | Desktop, ultrawide |

- Always test at 320px width: WCAG 1.4.10 requires reflow at 320 CSS px (a 1280px viewport at 400% zoom) without two-dimensional scrolling for normal content.
- Text must survive 200% resize (1.4.4) and user spacing overrides (1.4.12); avoid fixed heights on text containers.
- Layouts move from one pane on compact to two or three panes on expanded and above; decide what to reveal, split or reorder per breakpoint.

## Columns and gutters

- Mobile 4 columns, tablet 8, desktop 12; gutter 16-24px; outer margin 16px mobile, 24-32px desktop.
- Carbon 2x grid uses an 8px mini unit with 16px padding and fixed margins inside each breakpoint; its column counts are 4 / 8 / 16 at 320 / 672 / 1056px.
- Cap the content container (e.g. 1200-1440px) and centre it; let dashboards go fluid.
- Use intrinsic layout where possible: `grid-template-columns: repeat(auto-fit, minmax(min(16rem, 100%), 1fr))` avoids most media queries.
- Container queries (`@container`) beat viewport queries when a component is reused in a sidebar and in full width.

## Visual hierarchy

- One `h1` per page; heading levels never skip; labels match the visible copy (2.4.6).
- One primary action per view. Secondary and tertiary actions are visually quieter; destructive actions never take the primary slot.
- Hierarchy order of power: size, then spacing, then weight, then colour. If colour is doing the work, check 1.4.1.
- Grouping: proximity and alignment tie related fields; cards separate independent objects. Don't rely on borders for grouping.
- Progressive disclosure: show the common path, tuck advanced options behind a disclosure button with `aria-expanded`.
- Reading order in the DOM matches visual order (2.4.3); CSS `order` and grid placement can lie to keyboard and screen-reader users.

## Whitespace and density

- Space within a group is smaller than space between groups; that ratio carries most of the perceived structure.
- Section padding >= 24px; card padding 16-24px; form field vertical gap 16-24px; label-to-input 4-8px.
- Prose measure around 45-75 characters; short blocks may be centred, long copy left-aligned.
- Row heights: compact 32px, default 40px, comfortable 48px; keep one density per surface.
- Vertical rhythm on the 4/8px scale; larger jumps (24, 32, 48, 64) for section breaks.

## Adaptive proportion

- Images and media: `aspect-ratio` plus `max-width: 100%`; never stretch a raster past its intrinsic size.
- Type and spacing may scale with `clamp()` but body text never drops below 16px and spacing never below 4px.
- Touch targets: 24x24px minimum at any pointer (WCAG 2.5.8 AA), 44x44 recommended for touch (2.5.5 AAA), with spacing between neighbours when smaller.
- Sticky elements need `scroll-padding-top` on the scroll container equal to their height so focused fields are not hidden (2.4.11).
- Dialog and drawer widths: use `min(100% - 2rem, 32rem)` style clamps, not fixed pixel widths.
- Zoom to 400% at 1280px and confirm nothing overlaps or clips; horizontal scrolling is only acceptable for tables, maps, code and media.

## Review passes

1. Squint or blur test: is the primary task still the first thing you see?
2. 320px pass: does everything stack, wrap, and remain operable with no horizontal scroll?
3. Long-content pass: 3-line titles, 80-character emails, CJK/RTL text, missing images.
4. Density pass: compare a new screen with an existing one at the same breakpoint.

## Sources

- Material 3 breakpoints: https://m3.material.io/foundations/layout/breakpoints/overview
- Carbon 2x grid: https://carbondesignsystem.com/building-blocks/foundations/2x-grid/overview
- WCAG 1.4.10 Reflow: https://www.w3.org/WAI/WCAG22/Understanding/reflow.html
- WCAG 2.5.8 Target Size (Minimum): https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html
