---
name: hyperframes_three_d_scene
description: Use when a HyperFrames scene needs real 3D or WebGL.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [HyperFrames, Three.js, WebGL, 3D]
    category: hyperframes
    requires_toolsets: [terminal, file]
---

# HyperFrames 3D scene

Builds a Three.js/WebGL scene inside a HyperFrames composition that renders deterministically:
frames come from seeking, not from a live loop. Covers renderer setup, the render call,
camera and light, model loading and the frame budget. It does not do the timing of the piece
(`hyperframes_motion_and_speed_ramps`).

## When to Use

- "animación 3D", "un logo/objeto girando", "three.js en el video", "3D orbit"
- The composition needs a canvas, a camera, or a model rather than DOM elements.
- A 3D scene renders in the preview but comes out black, frozen or different in the MP4.
- Before adding camera moves or lighting rigs to an existing scene.

## Prerequisites

- A working project (`hyperframes_project_setup`) and a GPU or software GL in the render
  browser. This box is an Intel iGPU: keep effects cheap.
- Three.js from a pinned CDN module URL; no bundler required.

## How to Run

```text
/hyperframes-three-d-scene make the product box orbit with a slow camera push
```

## Quick Reference

| Need | Pattern |
|---|---|
| Import | `import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.184.0/build/three.module.js"` |
| Renderer | `new THREE.WebGLRenderer({ canvas, antialias: true })`, `setPixelRatio(1)`, `setSize(w, h, false)` |
| Frame draw | a function `render()` that reads your `state` and calls `renderer.render(scene, camera)` |
| Drive it | GSAP tween on a plain `state` object with `onUpdate: render` |
| Expose | `window.__hfThreeRender_<slug> = { state, render }` |
| Register | `window.__timelines[<compositionId>] = tl` |
| 3D snapshot check | `npx hyperframes snapshot --angle iso --at 1,3` |
| Model | `GLTFLoader` / `TextureLoader` — they queue on `THREE.DefaultLoadingManager` |

## Procedure

1. **One canvas per scene, sized in CSS.** Let the canvas fill its host (`width/height: 100%`)
   and pass the pixel size to `setSize(w, h, false)`; `setPixelRatio(1)` keeps output identical
   between preview and render.
2. **Own the clock.** No `requestAnimationFrame`, no `THREE.Clock`, no `Date.now()` in the draw
   path. The runtime sets `window.__hfThreeTime` on every seek and dispatches a seek event; the
   only thing that advances your scene is the timeline. A live loop makes the MP4 depend on
   machine speed.
3. **Draw in `onUpdate`.** Tween a `state` object (`{ progress: 0 }`), do the scene math from
   that value, call `render()` at the end. The official orbit example does exactly this:
   `tl.to(state, { progress: 1, duration: 4, ease: "none", onUpdate: render }, 0.5)`.
4. **Use `fromTo` for anything that must survive a backward seek.** `to()` alone drifts when the
   playhead jumps; `fromTo` re-establishes both ends.
5. **Let the loaders be seen.** Textures and GLB files must go through Three's loaders so the
   runtime's LoadingManager hook waits for them before the frame is declared ready; a manual
   `fetch` + `Texture` bypasses that and produces intermittent black frames.
6. **Camera**: `PerspectiveCamera(fov, w/h, 0.1, 100)`, distance chosen so the subject fills
   ~60% of the frame. Animate `position` and `lookAt` targets, never the projection matrix.
7. **Light**: one ambient plus one directional is enough for product-style scenes; metalness
   needs an environment (`RoomEnvironment` or a small HDR) or it renders black.
8. **Budget for an iGPU**: ≤50k triangles for a moving scene, one shadow-casting light at most,
   no post-processing chain beyond a single effect. Check the render time after the first pass.
9. **Dispose what you replace** (`geometry.dispose()`, `texture.dispose()`, `renderer.dispose()`)
   when a scene is torn down between compositions; leaks show up as a crash late in a long film.
10. **Verify in 3D**: `snapshot --angle iso` renders the stage tilted, which exposes occlusion and
    depth errors that a front view hides.

## Pitfalls

- **`renderer.setAnimationLoop`** — the single most common cause of a video that looks right in
  preview and wrong in the MP4.
- **Canvas sized by the drawing buffer** (`canvas.width = innerWidth`): the render captures a
  different pixel grid than the preview.
- **`setPixelRatio(window.devicePixelRatio)`**: 2× on the render browser, doubling cost and
  changing antialiasing between machines.
- **Black scene**: missing lights, a material with `metalness` but no environment, or a camera
  inside the geometry.
- **Textures not ready at frame 0** because they were loaded outside Three's loaders.
- **Tweens on `renderer` or `camera` internals** instead of on your own state: not seekable.
- **`console.log` in the draw path**: it runs thousands of times and slows the capture.
- **Hybrid DOM + WebGL** without a shared clock: the div animates ahead of the canvas and the
  composite looks detached.

## Verification

```text
npx hyperframes snapshot --at 0,1,2 --angle iso && npx hyperframes check
```

Snapshots at three moments show different, correctly lit geometry (not a black or identical
frame), the tilted view exposes no clipping, and `check` passes with no WebGL warning.
