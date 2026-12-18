# Enter, exit, AnimatePresence and staggered choreography

How elements mount, leave and cascade in Motion for React. Sources: motion.dev AnimatePresence, animation, stagger and useReducedMotion docs.

## Enter and exit

- Enter: `initial={{ opacity: 0, y: 8 }}` then `animate={{ opacity: 1, y: 0 }}`; exit: `exit={{ opacity: 0, y: -4 }}`.
- Typical enter is opacity plus 8-12px of travel over 0.2-0.25s; exit is shorter (0.15s) and fades without travel on dense screens.
- `initial={false}` renders at the `animate` values on mount and skips the intro; use it for URL-driven initial state and SSR.
- `exit` accepts a target object or a variant label, same as `animate`.
- Exit animations only run for components inside `AnimatePresence`.

## AnimatePresence

- Import: `import { AnimatePresence, motion } from "motion/react"`.
- It watches its direct children leave the React tree (conditional render, key change, list removal).
- Every conditional child needs a stable unique `key`. Changing the key makes a new element and triggers exit + enter.
- `mode` values:
  - `sync` (default): entering and exiting animate together; fine for independent elements, can overlap.
  - `wait`: entering waits until the exiting child has finished; use for one-at-a-time swaps.
  - `popLayout`: exiting child is taken out of flow with `position: absolute` so siblings reflow immediately; the animating parent must not be `position: static`. Since a transformed element becomes the offset parent of its children, give the animating parent a non-static position when combining with layout animations.
- `initial={false}` on the wrapper disables the mount animation of children already present.
- `custom` passes fresh data to exiting children: `<AnimatePresence custom={direction}>` with dynamic variants `hidden: (dir) => ({ x: dir === 1 ? -300 : 300, opacity: 0 })`.
- `usePresenceData()` reads that custom value inside the child; `useIsPresent()` reports presence.
- Manual control: `usePresence()` returns `[isPresent, safeToRemove]` for custom timers.
- Nested `AnimatePresence` stops propagating exits unless marked `propagate`.
- Accessibility: Motion sets `inert` on exiting children, so they cannot be focused or clicked and are ignored by assistive tech; no manual `pointer-events: none` or `aria-hidden` needed.
- Layout + presence: shared element transitions rely on this pairing (docs in `motion_layout_and_gestures`).

## Variants orchestration

```tsx
const list = {
  hidden: { opacity: 0 },
  show: { opacity: 1, transition: { delayChildren: stagger(0.06), when: "beforeChildren" } },
}
const item = { hidden: { opacity: 0, y: 8 }, show: { opacity: 1, y: 0 } }
```

- `when: "beforeChildren"` runs the parent transition before children; `"afterChildren"` reverses the order (useful for exits).
- `delayChildren` adds a delay or a `stagger()` distribution before child variants start.
- `staggerChildren` (older variants key) adds a fixed delay between each child; docs now prefer `delayChildren: stagger(step)` because it exposes origin, grid and easing.
- `stagger(step, options)` accepts a step in seconds and options `startDelay` (seconds, may be negative to start mid-way), `from`, `grid`, `ease`.
- `from`: `"first"` (default), `"center"`, `"last"`, `"edges"`, `"random"`, or a numeric index.
- `grid: [columns, rows]` makes the cascade ripple in two dimensions from the `from` origin.
- Exit choreography: exit stagger is shorter than entry (e.g. 0.02-0.03s) and often `from: "last"`.
- Stagger only small elements (rows, chips, cells). Never stagger large cards whose own transition is long; the total delay reads as lag.
- Total cascade budget: roughly 0.4-0.5s for a list including item duration.

## Reduced motion

- `<MotionConfig reducedMotion="user">` at the app root: transform and layout animations are disabled; `opacity`, `backgroundColor` and other non-transform values keep animating. Values: `"user"` | `"always"` (debug) | `"never"` (default, so it must be set).
- `useReducedMotion()` returns a boolean and updates live when the OS setting changes. Use it when you compute values yourself: manual parallax offsets, `x` targets in JS, autoplay `<video>`, confetti, autoplaying carousels.
- Pattern: `const reduce = useReducedMotion(); const animate = reduce ? { opacity: isOpen ? 1 : 0 } : { x: isOpen ? 0 : "-100%" }`.
- WCAG notes: auto-moving content over 5s needs pause/stop/hide (2.2.2); nothing flashes more than 3 times per second (2.3.1); motion from interaction should be disableable (2.3.3 AAA).

## Sources

- AnimatePresence: https://motion.dev/docs/react-animate-presence
- stagger(): https://motion.dev/docs/stagger
- useReducedMotion: https://motion.dev/docs/react-use-reduced-motion
- MotionConfig: https://motion.dev/docs/react-motion-config
