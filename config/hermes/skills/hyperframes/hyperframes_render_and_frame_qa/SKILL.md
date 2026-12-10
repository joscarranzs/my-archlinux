---
name: hyperframes_render_and_frame_qa
description: Use when checking frames or producing the MP4.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [HyperFrames, Render, QA, Snapshot]
    category: hyperframes
    requires_toolsets: [terminal, file, coding]
---

# Render and frame QA

Turns a composition into a verified MP4: exact frames captured as images, a contact sheet read
with `vision_analyze`, then the render with the flags that matter. It catches what `check`
cannot see — black frames, clipped text, wrong duration, silent audio.

## When to Use

- "renderiza", "saca el mp4", "revisa los fotogramas", "salió negro/sin audio"
- After every visual change, before delivery.
- The MP4 differs from the preview, or a render is slower than expected.

## Prerequisites

- `check` and `lint` clean (`hyperframes_project_setup`).
- `unzip` installed and `npx hyperframes doctor` with no ✗.
- `ffprobe` for the output, `python3` + PIL for pixel checks.

## How to Run

```text
/hyperframes-render-and-frame-qa verify the frames, then render the 1080p MP4
```

## Quick Reference

| Task | Command |
|---|---|
| Validate structure | `npx hyperframes check` |
| Lint | `npx hyperframes lint` |
| Frames at times | `npx hyperframes snapshot --at 0,1.5,4` |
| N even frames | `npx hyperframes snapshot --frames 8` |
| Range only | `npx hyperframes snapshot --range 2,5 --frames 6` |
| Tilted 3D check | add `--angle iso\|top\|side` |
| Zoom into text | add `--zoom "#title"` (`--zoom-scale 3`) |
| Compare to footage | add `--against reference.mp4` |
| Render | `npx hyperframes render --output out.mp4` |
| Deterministic | `npx hyperframes render --docker --output out.mp4` |
| Format | `--format webm\|mov\|hls` |
| Verify the file | `ffprobe -v error -show_entries format=duration,size -of json out.mp4` |

## Procedure

1. **Snapshot before rendering.** `snapshot` writes PNGs plus `contact-sheet.jpg` under
   `.hyperframes/artifacts/snapshots/<id>/` — one image to hand to `vision_analyze` with a
   concrete question: clipped text, empty frames, wrong colours, misalignment.
2. **Pick the moments deliberately**: first frame, each transition midpoint, last frame. The
   default adds an end-of-timeline still; `--no-end` for only yours.
3. **Read the frames with vision, not hope.** Ask for text cut at the edges, black or flat
   frames, and elements present in one still and gone in the next.
4. **Measure what vision cannot**: sample pixels with PIL (is it actually black?), and `ffprobe`
   the duration and audio streams of the rendered file.
5. **Render** with an output path you can find later; `--docker` when the file must be identical
   across machines or the local Chrome misbehaves.
6. **Read the warnings.** "BeginFrame did not run … fewer `--workers` may help" still produces a
   file, but means capture was slow. On this iGPU a 10 s 1080p film took ~19 s; a 60 s film is
   minutes.
7. **Check audio** when the piece has sound: `ffprobe` for streams, and
   `ffmpeg -i out.mp4 -af ebur128 -f null -` for levels. Silence with audio in the project is
   usually a clip whose `data-duration` falls outside the root.
8. **Report** path, duration, size and the moments inspected. Keep the snapshots until the user
   has seen them.

## Pitfalls

- **Rendering an unseen composition.** `check` validates structure, not meaning.
- **Trusting the preview's duration**: the root `data-duration` is the output window; longer
  media is cut, not stretched.
- **Black frames from WebGL** — see `hyperframes_three_d_scene` (no rAF, loaders, lights).
- **Fonts** used only by script-created text may not be loaded at capture; `document.fonts.load()`
  first.
- **Byte-identical output expected without `--docker`**: Chrome version and encoder settings
  differ between runs.
- **Committing `.hyperframes/`**: caches and artifacts.
- **Two renders at once** share the frames cache directory.

## Verification

```text
npx hyperframes snapshot --frames 6 && npx hyperframes render --output out.mp4 && ffprobe -v error -show_entries format=duration -of default=nw=1 out.mp4
```

The contact sheet shows no clipped or empty frame, the MP4 duration matches `data-duration`, and
the size is plausible for its length.
