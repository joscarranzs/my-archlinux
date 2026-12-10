---
name: hyperframes_motion_and_speed_ramps
description: Use when timing, easing or slow motion is the problem.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [HyperFrames, GSAP, Speed-Ramp, Slow-Motion]
    category: hyperframes
    requires_toolsets: [terminal, file]
---

# Motion and speed ramps

Authors the time layer of a HyperFrames piece: seekable GSAP timelines, easing, and playback
speed changes — the slow-motion/speed-ramp effect — including the distinction that trips
everyone: rate lanes only exist for `<video>` and `<audio>`, never for a canvas.

## When to Use

- "slow motion", "cámara lenta", "acelera al ritmo", "speed ramp", "el timing no cuadra"
- Motion looks right in the preview and different in the render.
- A clip must slow into a beat and speed out of it.
- Before rendering anything with music, beats or a hero moment.

## Prerequisites

- `hyperframes_project_setup` done; the composition has an explicit `data-duration`.
- GSAP from the CDN the project already uses (`gsap@3.x`).
- Audio/video assets for real rate ramps; a 3D slow motion is authored differently (below).

## How to Run

```text
/hyperframes-motion-and-speed-ramps slow the product clip into the drop at 2s
```

## Quick Reference

| Need | How |
|---|---|
| Seekable motion | `const tl = gsap.timeline({ paused: true })` + `window.__timelines[<id>] = tl` |
| Both ends fixed | `tl.fromTo(sel, from, to, position)` |
| Beat sync | position parameter in seconds, `tl.fromTo(..., 2.4)` |
| Clip slow motion | `data-automation` rate lane on the `<video>`/`<audio>` |
| Constant speed | `data-playback-rate="0.5"` (a lane, if present, wins) |
| 3D / DOM slow motion | retime the GSAP tween (`duration`), or bake to a video and ramp that |
| Motion blur | project guide: animate transforms, not layout; blur scales with speed |

Rate lane shape (seconds from the clip's start, not the composition):

```html
<video src="clip.mp4" data-start="0" data-duration="4" data-track-index="0"
  data-automation='{"version":1,"lanes":[{"target":"rate","points":[
    {"t":0,"v":1},{"t":2,"v":4},{"t":2.01,"v":0.5},{"t":4,"v":0.5}]}]}'></video>
```

## Procedure

1. **Write the time map first**: what happens at which second, and which moments must land on a
   beat. A timeline without positions is a set of tweens hoping to line up.
2. **One paused timeline per composition**, registered on `window.__timelines[<id>]`. Nesting
   works through `data-composition-src` on a host element; never add a child timeline to the
   parent's.
3. **Give every important tween an explicit position** (`0`, `0.6`, `2.4`), and prefer `fromTo`
   so backward seeks land on the same values.
4. **Slow motion depends on the medium**:
   - `<video>`/`<audio>` → a `rate` lane in `data-automation`. Points are `{t, v, curve?}` with
     `t` in seconds from the clip start, `v` the multiplier clamped to `0.1`–`10`, interpolated
     on a **logarithmic** scale, `curve` −1…1 bending the segment. `1` is normal, `0.5` is half
     speed, `4` is 4×. A ramp wins over `data-playback-rate`. Audio keeps pitch; the render
     time-stretches in quarter-second slices, so it follows the curve closely, not exactly.
   - 3D, DOM or canvas → there is no rate lane. Slow motion means **more duration for the same
     motion**: extend the tween, reduce the distance per second, or render the scene to a video
     and ramp that file. Trying to write a rate lane on a canvas silently does nothing.
5. **Build the ramp from a preset shape** if you want a known feel: the browser editor's Speed
   presets translate to points — Montage, Hero, Bullet, Jump cut, Flash in, Flash out. Copy the
   points, keep them in the HTML.
6. **Keep media out of the timeline**: do not `play()` or set `currentTime` from GSAP; clip
   visibility and media playback belong to the runtime's `data-start`/`data-duration`.
7. **Animate transforms and opacity**, not `top`/`width`/`height`; layout animation is both slow
   and not seekable in a deterministic way.
8. **Check the moments, not the motion**: `snapshot --at <the beat seconds>` and compare frames.
   A ramp that is 30 ms off looks fine in motion and wrong in stills.
9. **Render once at the end** (`--docker` when the output must be byte-stable across machines).

## Pitfalls

- **A rate lane on a canvas or a `<div>`** — silently ignored, so the "slow motion" never happens.
- **`t` read as composition time**: it is seconds from the clip's own start; a lane that starts
  at 2 s on a clip starting at 3 s fires at 5 s of the film.
- **Speeds outside 0.1–10** are clamped, not errors: a `0.02` request is just 0.1.
- **Linear mental model**: the interpolation is logarithmic, so 0.5→2 passes through 1 at the
  midpoint; halfway in time is not halfway in speed.
- **`to()` with a later `set()`** to reset state: the reset does not apply on backward seeks.
- **Transport speed confused with clip speed**: the viewer's 0.25–2× multiplies the clip's rate.
- **Audio ramps at extreme ratios** sound stretched; the render approximates, and very slow
  audio is recognisably processed.
- **Timing fixed by eyeballing the preview**, which runs at whatever the machine can do.

## Verification

```text
npx hyperframes snapshot --at 0,1.9,2.1,3.5 --no-end
```

Frames either side of each ramp point differ in the way the time map says they should, and
`npx hyperframes check` passes with no speed-lane warning.
