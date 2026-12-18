# Scroll-linked animations and pointer gestures

Scroll APIs (`whileInView`, `useScroll`, `useTransform`, `useSpring`) and gesture props (`whileHover`, `whileTap`, `whileFocus`, `whileDrag`, `drag`) in Motion for React. Sources: motion.dev scroll animations, gesture, drag and useReducedMotion docs, Motion 15.x.

## Scroll-triggered vs scroll-linked

| Kind | API | Use |
| --- | --- | --- |
| Triggered | `whileInView` + `viewport`, or `useInView(ref)` for state | Fade or reveal an element once when it enters the viewport |
| Linked | `useScroll()` returning `scrollX`/`scrollY` and `scrollXProgress`/`scrollYProgress` | Progress bars, parallax, sticky horizontal sections, tied to scroll position |

### Scroll-triggered

- `<motion.div initial={{ opacity: 0, y: 12 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.3 }} />`.
- `viewport.once: true` plays only the first time; without it the element animates back out when it leaves.
- `viewport.root` takes a ref to a scrollable ancestor; `amount` sets how much must be visible; `margin` adjusts the root margin.
- `useInView(ref, options)` returns a boolean for React state or for non-motion elements.
- Scroll-triggered animations use a pooled IntersectionObserver; they are cheap.

### Scroll-linked

- `const { scrollYProgress } = useScroll({ target: ref, offset: ["start end", "end start"] })` tracks an element's trip through the viewport.
- Without `target`, `useScroll()` tracks overall page scroll; `container: ref` switches to an element scroller.
- `useMotionValueEvent(scrollY, "change", (v) => ...)` plus `scrollY.getPrevious()` gives scroll direction for hide-on-scroll headers.
- Map values with `useTransform(progress, [0, 1], ["blur(0px)", "blur(10px)"])` or multiple outputs with a named object; `{ clamp: false }` lets values run past the range.
- Smooth with `const smooth = useSpring(scrollYProgress, { stiffness: 100, damping: 30, restDelta: 0.001 })` and bind the motion value, not state, to `style`.
- Motion uses native `ScrollTimeline` where available for hardware-accelerated scroll-linked effects.
- Progress bar pattern: `<motion.div style={{ scaleX: scrollYProgress, originX: 0 }} />`.
- Horizontal section: tall wrapper with a `position: sticky` child, map progress to `x`.
- Parallax: background moves less than foreground (e.g. 0.5px vs 2px per scroll px); keep offsets small and apply to `transform` only.
- Reduced motion: wrap parallax values with `useReducedMotion()`; when true pass `0` instead of the transformed value and skip autoplay sections. `MotionConfig` does not zero scroll transforms for you.

## Gesture props

- `whileHover`, `whileTap`, `whileFocus`, `whileDrag` take a target or variant label and animate while the gesture is active, then return to `animate`.
- `whileFocus` follows the same rules as CSS `:focus-visible` (keyboard focus on non-inputs, any focus on inputs).
- `whileTap` fires with the primary pointer down and released on the same element; Enter on a focused element triggers the tap events too, so the control stays keyboard accessible.
- Tap options: `tap={{ count: 2, countTimeout: 0.3 }}` for double tap; `tap={{ hold: 0.5 }}` for long press; `tap={{ hold: 0.4, repeat: 0.1 }}` for hold-to-repeat. `whileTap` starts on press down; `onTap` fires on release.
- `propagate={{ tap: false }}` stops a child tap from bubbling to a parent's presets; `-Capture` handlers stop pointer events before the gesture starts.
- Hover/tap only scale small: 1.02-1.05 on hover, 0.97-0.98 on tap; animate transform and opacity, not width/height/box-shadow.
- Gestures do not work on SVG `filter` elements; put gesture props on the parent `svg` and use variants.

## Drag

- `drag` (both axes), `drag="x"` or `drag="y"` (axis lock).
- `dragConstraints` is pixel numbers (`{ left, right, top, bottom }`) or a ref to the bounding container.
- `dragElastic` is 0 (rigid) to 1 (full movement) for stretching past constraints; `dragMomentum={false}` disables inertia.
- `dragTransition={{ bounceStiffness: 600, bounceDamping: 10 }}` tunes release physics; `power` and `timeConstant` shape inertia.
- `dragDirectionLock` locks to the first axis moved; `whileDrag={{ scale: 1.03 }}` gives the lift.
- Events: `onDragStart`, `onDrag`, `onDragEnd` receive `(event, info)` where info has `point`, `delta`, `offset` and `velocity`; use velocity in `onDragEnd` to decide dismiss vs snap back.
- `useDragControls()` with `dragControls` and `dragListener={false}` starts dragging from a separate handle; `controls.start(event, { snapToCursor: true })`.
- `dragSnapToOrigin` and `dragConstraints` ref pairs are common for sheets: constrain to container, release to origin or dismiss by threshold.
- Dragging inside a CSS-transformed parent: pass the parent ref to `correctParentTransform(ref)` and feed it to `MotionConfig transformPagePoint` so pointer and element share coordinates.
- Touch: a draggable surface competes with scroll; lock an axis and use `touch-action: none` on that surface only.
- Accessibility: dragging is never the only way to do something (WCAG 2.5.7). Provide buttons or keyboard controls for reorder, sliders and dismissible sheets; keep accessible names on the drag handle.

## Sources

- React scroll animation: https://motion.dev/docs/react-scroll-animations
- Gesture animation: https://motion.dev/docs/react-gestures
- Drag animation: https://motion.dev/docs/react-drag
- useReducedMotion: https://motion.dev/docs/react-use-reduced-motion
