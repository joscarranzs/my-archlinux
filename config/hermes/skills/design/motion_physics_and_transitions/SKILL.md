---
name: motion_physics_and_transitions
description: Use when defining spring, easing and exit motion presets.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: design
    tags: [Design, Motion, Animation, React]
    related_skills: [layout_and_component_craft, motion_layout_and_gestures]
---

# Motion physics and transitions

Defines the timing layer for Motion (the React animation library formerly called Framer Motion, imported from `motion/react`): spring and ease presets, coherent durations, enter/exit with `AnimatePresence`, staggered choreography and app-wide reduced-motion handling. Layout, scroll and gesture motion belong to `motion_layout_and_gestures`.

## When to Use

- "set up motion presets", "define spring and easing tokens", "animate enter/exit"
- A React codebase uses Motion and needs consistent timing plus stagger.
- The app must honor the OS reduced-motion setting everywhere.

Don't use for: shared layout, `layoutId`, scroll or drag work (`motion_layout_and_gestures`); CSS-only token tables (`design_foundations_and_tokens`).

## Prerequisites

Motion installed (`npm i motion`, current line 15.x; `framer-motion` still publishes the same API). Imports come from `motion/react`; Next.js server components use `motion/react-client`.

## How to Run

Copy `templates/motion-presets.tsx` into the app, wrap the root with its `MotionProvider`, then scan changed files:

```
python3 scripts/motion_lint.py src
```

## Quick Reference

| Topic | Covers | File |
| --- | --- | --- |
| Springs and easing | physics vs duration/bounce, `visualDuration`, curves, duration ladder | `references/springs-and-easing.md` |
| Enter/exit and stagger | `AnimatePresence` modes, keys, variants, `stagger()` | `references/transitions-and-presence.md` |
| Presets | typed durations, easings, springs, `MotionProvider` | `templates/motion-presets.tsx` |
| Lint | spring duration, long tweens, missing presence, reduced-motion policy | `scripts/motion_lint.py` |

## Procedure

1. Inventory every animation and label it feedback (hover/tap), transition (enter/exit) or choreography (list/page). Done when each has a named preset candidate.
2. Define 3-4 springs (snappy, gentle, bouncy, layout) and 2-3 curves (standard, enter, exit) in one module; put durations on a 0.1 to 0.4s ladder. Details in `references/springs-and-easing.md`.
3. Wrap the app root in `<MotionConfig transition={...} reducedMotion="user">` and pass the default spring/curve from the presets module. Done when no component relies on library defaults.
4. Animate enters with `initial` + `animate` and exits with `exit` inside `AnimatePresence`, giving every conditional child a stable unique `key`; pick `sync`, `wait` or `popLayout` per `references/transitions-and-presence.md`.
5. Orchestrate sequences through variants: parent `delayChildren: stagger(0.05)` and `when: "beforeChildren"` or `"afterChildren"`; exits go faster and may stagger `from: "last"`.
6. Handle reduced motion at both levels: `MotionConfig` drops transform/layout animation automatically; use `useReducedMotion` only for values you compute in JS (parallax, autoplay video, manual loops).
7. Run `scripts/motion_lint.py src`, clear findings, and test with the OS reduced-motion switch plus 4x CPU slowdown.

## Pitfalls

- A physics spring ignores `duration`; to time a spring use `visualDuration` (seconds) with `bounce`, or `duration` together with `bounce`.
- `bounce` runs -1 to 1: `0` is critically damped, negative is overdamped, `1` is extremely bouncy; default is `0.25`.
- `AnimatePresence` keys its direct children; a missing or changing key silently skips the exit animation.
- `mode="wait"` delays the entering child until exit finishes; `popLayout` absolutely positions the exiting child and needs a non-static parent.
- Exiting children are made `inert` automatically; don't add your own pointer-events hacks.
- Library defaults differ by value: transforms use springs, opacity and colour use a short tween.
- Nested stagger lists multiply delays; keep the whole cascade near 400ms.
- `reducedMotion` defaults to `"never"`, so it must be set explicitly or nothing changes.

## Verification

`scripts/motion_lint.py src` exits 0, toggling OS reduced motion leaves only opacity/colour transitions running, and every exit plays without missing-key warnings in the console.
