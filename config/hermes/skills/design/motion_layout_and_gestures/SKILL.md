---
name: motion_layout_and_gestures
description: Use when animating shared layout, scroll or gestures.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: design
    tags: [Design, Motion, Layout, Gestures, Scroll]
    related_skills: [motion_physics_and_transitions, layout_and_component_craft]
---

# Motion layout and gestures

Builds shared layout transitions, scroll-linked motion and pointer or touch gestures with Motion for React: `layout`, `layoutId`, `useScroll`, `whileHover`, `whileTap` and `drag`, always animating GPU-light properties. It assumes the timing presets from `motion_physics_and_transitions` and leaves token definitions to `design_foundations_and_tokens`.

## When to Use

- "animate a shared element", "tabs underline", "reorder list animation"
- "parallax", "scroll progress bar", "reveal on scroll"
- "drag to dismiss", "swipe gesture", "whileHover / whileTap"

Don't use for: springs, easing, durations, AnimatePresence modes or root setup (`motion_physics_and_transitions`); CSS state matrices (`layout_and_component_craft`).

## Prerequisites

Motion 15.x installed (`npm i motion`), imports from `motion/react`. Presets come from the sibling skill's template. Tests that drag under non-Jest runners need `await preloadFeatures()` in setup because drag code loads asynchronously.

## How to Run

Copy or adapt patterns from `templates/layout-gesture-examples.tsx`, then run:

```
python3 scripts/gesture_audit.py src
```

## Quick Reference

| Topic | Covers | File |
| --- | --- | --- |
| Layout and shared elements | `layout`, `layoutId`, `LayoutGroup`, `layoutScroll`, `layoutRoot`, `mass: "auto"`, `arc()` | `references/layout-and-shared.md` |
| Scroll and gestures | `whileInView`, `useScroll`, `useTransform`, `useSpring`, hover/tap/focus/drag, drag physics | `references/scroll-and-gestures.md` |
| Code patterns | tabs underline, shared card-modal, progress bar, draggable sheet, pressable button | `templates/layout-gesture-examples.tsx` |
| Audit | layout-prop animation, exit without presence, drag and parallax checks | `scripts/gesture_audit.py` |

## Procedure

1. Classify each effect as layout change (reorder, expand, shared element), scroll effect (triggered or linked) or pointer gesture. Done when each maps to one API.
2. For layout changes add `layout` to the element that moves or resizes; wrap independently re-rendering groups in `<LayoutGroup>`; add `layoutScroll` on scrollable ancestors and `layoutRoot` on fixed containers. Follow `references/layout-and-shared.md`.
3. Shared elements: give both states the same `layoutId`, unique per logical element, and render the entering state inside `AnimatePresence` so it can animate back. The transition of the element being animated to wins.
4. Fix distortion: use `layout="position"` when size changes distort children, add `layout` to children to counter-scale, `mass: "auto"` for bigger-feels-heavier, and `transition.layout` for a dedicated curve.
5. Scroll-triggered reveals use `whileInView` with `viewport={{ once: true, amount: 0.3 }}`; scroll-linked effects use `useScroll({ target, offset })` plus `useTransform`, optionally smoothed with `useSpring`.
6. Gestures: `whileHover`, `whileTap` (scale about 0.97-0.98), `whileFocus` (follows `:focus-visible`), `drag` with axis, constraints, elasticity and momentum; read `info.velocity` in `onDragEnd` to snap, dismiss or restore.
7. Keep animation on `transform` and `opacity` only; never animate width, height, top, left or box-shadow. Let Motion manage `will-change`.
8. Run `scripts/gesture_audit.py src` and test with OS reduced motion on, plus 4x CPU throttling for scroll and drag.

## Pitfalls

- Animating `width`, `height`, `top` or `left` forces layout every frame; use a transform or the `layout` prop.
- Duplicate `layoutId` values across unrelated lists make elements teleport between them; keep ids unique per logical item.
- Layout animation scales the box and distorts children; add `layout` to children or switch to `layout="position"`.
- Without `layoutScroll` inside an overflow container, measurements use the wrong scroll offset; without `layoutRoot` on fixed headers, children jump.
- Dragging inside a CSS-transformed ancestor moves the wrong distance; pass the parent ref through `correctParentTransform(ref)` to `MotionConfig`.
- On touch, drag competes with page scroll: lock one axis (`drag="x"`) and give the drag surface `touch-action: none` only where needed.
- `reducedMotion="user"` disables layout animation, but a parallax built on `useScroll` still needs `useReducedMotion` to zero the offset and skip autoplay.
- Drag-only reorder or sliders fail WCAG 2.5.7; add buttons or keyboard controls for the same action.
- Motion sets `draggable="false"` on the motion element, yet child `<img>` elements still need `draggable={false}` to avoid the ghost image.

## Verification

`scripts/gesture_audit.py src` exits 0; with OS reduced motion enabled no layout or scroll transform runs and parallax offsets stay zero; any drag interaction has a click or keyboard alternative that a Tab + Enter pass can operate.
