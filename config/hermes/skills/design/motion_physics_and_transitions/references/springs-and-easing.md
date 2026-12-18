# Springs, easing and duration presets

Timing primitives for Motion for React (`import { motion } from "motion/react"`). Sources: motion.dev transitions, spring, stagger and accessibility docs; Motion 15.x line checked against npm.

## Spring types

| Type | Set with | Behaviour | Pick when |
| --- | --- | --- | --- |
| Physics spring | `stiffness`, `damping`, `mass` (+ `velocity`) | Interruptible; inherits velocity from a gesture or interrupted animation | Hover, tap, drag, layout follow |
| Duration spring | `duration` + `bounce` | Lasts exactly `duration`, starts from rest, ignores velocity | Choreography that must line up with other timers |
| Visual-duration spring | `visualDuration` (seconds) + `bounce` | Bulk of motion lands by `visualDuration`, bounce settles after; still uses velocity | Default choice for UI springs |

- `bounce` ranges -1 to 1, default `0.25`. `0` is critically damped (no overshoot); negative values are overdamped (fast start, slow settle, no overshoot); `1` is extremely bouncy.
- `damping` default 10, `mass` default 1, `restSpeed` 0.1, `restDelta` 0.01. Set `stiffness` explicitly when you go the physics route instead of trusting a default.
- `visualDuration` overrides `duration`; `duration` alone on `type: "spring"` does nothing unless `bounce` is present.
- Duration-based springs can be generated as pure CSS (`spring(duration, bounce)` in Motion's CSS export) when you don't want to ship the JS runtime.
- Layout springs accept `mass: "auto"` (see `motion_layout_and_gestures`).

## Preset set

| Name | Transition | Feel | Use |
| --- | --- | --- | --- |
| `snappy` | `{ type: "spring", visualDuration: 0.2, bounce: 0.2 }` | quick, tiny overshoot | buttons, toggles, tooltips |
| `gentle` | `{ type: "spring", visualDuration: 0.35, bounce: 0 }` | settles cleanly, no overshoot | panels, cards, accordions |
| `bouncy` | `{ type: "spring", visualDuration: 0.5, bounce: 0.4 }` | playful | rare delight moments only |
| `layout` | `{ type: "spring", visualDuration: 0.4, bounce: 0.2, mass: "auto" }` | larger moves feel heavier | layout and shared element transitions |

Keep three or four springs in the product. A fifth name means the timing vocabulary is leaking.

## Easing

- Tween default duration is `0.3` (0.8 for multi-keyframe animations).
- Named curves: `linear`, `easeIn`, `easeOut`, `easeInOut`, `circIn`, `circOut`, `circInOut`, `backIn`, `backOut`, `backInOut`, `anticipate`.
- Custom curve: `ease: [0.2, 0, 0, 1]` (cubic-bezier x1, y1, x2, y2).
- Keyframes: `ease: ["easeIn", "easeOut"]` sets per-segment curves; `times: [0, 0.3, 1]` shifts keyframe positions.

| Token | Curve | Use |
| --- | --- | --- |
| `standard` | `[0.2, 0, 0, 1]` | state changes, colour, opacity |
| `enter` | `[0.05, 0.7, 0.1, 1]` | elements arriving (decelerate) |
| `exit` | `[0.3, 0, 0.8, 0.15]` | elements leaving (accelerate) |

Exits run faster than enters, about 70% of the duration.

## Duration ladder (seconds)

| Step | Value | Use |
| --- | --- | --- |
| micro | 0.1 | hover tint, press, checkbox tick |
| short | 0.15 | tooltip, small state |
| base | 0.2 | dropdown, inline message |
| medium | 0.3 | drawer, modal, toast |
| long | 0.4 | route or full-screen change |

Interaction feedback never exceeds 0.5s. Stagger steps run 0.03 to 0.08s and the full cascade stays around 0.4s.

## Defaults and overrides

- Motion picks a transition from the value type: physical properties (`x`, `y`, `scale`, `rotate`) get a spring; `opacity`, `color` and similar get a short ease.
- `transition` on a component or animation prop overrides the default. `MotionConfig transition={{...}}` sets it once for the tree.
- More specific transitions replace less specific ones wholesale. `inherit: true` merges instead:
  `transition={{ inherit: true, ease: "easeInOut" }}`.
- Per-value transitions use `default` plus key names: `transition={{ default: { type: "spring" }, opacity: { ease: "linear" } }}`.
- Reduced motion: `<MotionConfig reducedMotion="user">` disables transform and layout animations while keeping `opacity`/`backgroundColor`; default is `"never"`.

## Sources

- Transitions: https://motion.dev/docs/react-transitions
- spring(): https://motion.dev/docs/spring
- Accessibility: https://motion.dev/docs/react-accessibility
