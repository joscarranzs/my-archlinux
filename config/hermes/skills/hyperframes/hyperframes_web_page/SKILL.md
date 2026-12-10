---
name: hyperframes_web_page
description: Use when the same HTML must ship as a web page.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [HTML, Web, Responsive, Delivery]
    category: hyperframes
    requires_toolsets: [terminal, file]
---

# Web page from the same HTML

Turns the authored HTML into an actual web page: responsive, semantic, legible on a phone, with
the composition's visuals intact. A HyperFrames composition is a fixed 1920×1080 stage; a page
is a fluid viewport — same source, different constraints.

## When to Use

- "esto también como página web", "publícalo", "que se vea en el móvil"
- A landing page, a product section, or an interactive one-pager.
- A composition renders fine but the browser version is cropped or unscrollable.
- Before deploying to any static host.

## Prerequisites

- The HTML with its assets; `chromium` for screenshots; `python3` for the checker.
- `scripts/web_ready_check.py` for the mechanical checks.

## How to Run

```text
/hyperframes-web-page turn this hero composition into a responsive page
```

## Quick Reference

| Check | Pass condition |
|---|---|
| Viewport | `<meta name="viewport" content="width=device-width, initial-scale=1">` |
| Layout | no fixed `width:1920px` / `height:1080px` on `html`, `body` or the root |
| Type | `clamp()` or media queries, not one px size for every screen |
| Overflow | body scrolls; `overflow:hidden` only inside a component |
| Semantics | `header/main/section/footer`, one `h1`, real links |
| Images | `alt`, `width`/`height` or `aspect-ratio` |
| Motion | `@media (prefers-reduced-motion: reduce)` disables the timeline |
| Composition attrs | `data-composition-id` gone from the page root (or the page wraps one) |

## Procedure

1. **Decide the role**: the whole page, or a hero/section embedded in an existing site. That
   changes everything below.
2. **Strip the stage**: remove `data-composition-*` from the page root (keep them inside an
   embedded animation), replace fixed sizes with fluid ones (`min-height: 100svh`).
3. **Rebuild mobile-first**: one column under 640 px, two above, the wide composition as the
   ≥1280 px case. Test at 375, 768 and 1440.
4. **Keep typography from collapsing**: `clamp()` for display sizes, 45–75 characters per line,
   nothing below 14 px on screen (`typography_and_copy_fitting`).
5. **Make motion optional and cheap**: pause the timeline when the element leaves the viewport
   (IntersectionObserver) and skip it under `prefers-reduced-motion`.
6. **Run the checker**: `python3 scripts/web_ready_check.py index.html` — it flags the fixed
   stage, missing viewport, hidden overflow, missing `lang`/`alt` and empty links.
7. **Screenshot at three widths** (`chromium --headless --screenshot --window-size=375,812`) and
   inspect with `vision_analyze`; a layout that only works at desktop is not done.
8. **Ship as files**: a folder with `index.html` and `assets/`, relative paths only, no `file://`
   references.
9. **Check weight and contrast**: subsetted fonts, sized images, ≥4.5:1
   (`accessibility_and_contrast_auditing`).

## Pitfalls

- **Shipping the composition stage**: `width:1920px` on `html` gives every phone a horizontal
  scrollbar.
- **`overflow:hidden` on body**, copied from the composition, hides the footer forever.
- **Absolute positioning everywhere**: survives one viewport, breaks the next.
- **The timeline running at full rate while off screen.**
- **CDN assets without a fallback**, invisible offline or behind a blocker.
- **No `prefers-reduced-motion`**: a vestibular-accessibility problem, not a nicety.
- **Text baked into an image or a canvas**: unselectable, unsearchable, untranslatable.
- **Deploying `node_modules` or `.hyperframes/`** with the page.

## Verification

```text
python3 <skill_dir>/scripts/web_ready_check.py index.html && chromium --headless --screenshot=/tmp/w375.png --window-size=375,812 index.html
```

Checker exits 0, the 375 px screenshot shows no horizontal scroll and legible type, and the
composition attributes are gone from the page root.
