---
name: hyperframes_project_setup
description: Use when starting or repairing a HyperFrames project.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [HyperFrames, CLI, Project, Composition]
    category: hyperframes
    requires_toolsets: [terminal, file]
---

# HyperFrames project setup

Creates and repairs the project every other HyperFrames skill writes into: the composition
contract, the CLI loop, and the environment it needs. It does not design the video and does
not touch 3D — that is `hyperframes_three_d_scene`.

## When to Use

- "haz un video", "monta un proyecto de hyperframes", "esto no renderiza"
- First HyperFrames work in a folder, or a project that fails `check`.
- Before any 3D, deck or web delivery built from the same HTML.
- The CLI or the skills are out of date (`_meta.updateNotice` in `--json` output).

## Prerequisites

- Node ≥ 22.19 (`node -v`). The CLI runs through `npx hyperframes@latest`, no global install
  needed.
- **`unzip` must exist**, or the managed Chrome cannot be extracted and every render fails:
  `command -v unzip || sudo pacman -S unzip`. `npx hyperframes doctor` is the check.
- `ffmpeg`/`ffprobe` for encoding (present here, n9.1).

## How to Run

```text
/hyperframes-project-setup set up a 1080p project and show me the loop
```

## Quick Reference

| Task | Command |
|---|---|
| Environment audit | `npx hyperframes doctor` |
| New project | `npx hyperframes init <name> --non-interactive --skip-skills --skip-transcribe` |
| Portrait / square / 4K | add `--resolution portrait\|square\|4k` |
| Starter look | add `--example warm-grain\|swiss-grid\|blank` |
| From footage | add `--video clip.mp4` or `--audio track.mp3` |
| Preview | `npx hyperframes preview` (or `npm run dev`) |
| Validate | `npx hyperframes check` |
| Lint | `npx hyperframes lint` |
| Render | `npx hyperframes render --output video.mp4` |
| Machine-readable | append `--json` to any command that supports it |

## Procedure

1. **Audit the box first**: `npx hyperframes doctor`. Fix the ✗ lines before writing anything;
   `unzip` missing is fatal for rendering, whisper/TTS/BGM are optional.
2. **Scaffold non-interactively**: `--non-interactive` avoids prompts, `--skip-skills` stops the
   CLI from installing its skills into `~/.claude/skills` and `~/.agents/skills`, and
   `--skip-transcribe` avoids a whisper pass with no audio.
3. **Read the four generated files** before editing: `index.html` (the composition),
   `hyperframes.json` (paths for blocks/components/assets, `media.autoProxy`), `meta.json`
   (id/name/createdAt) and `package.json` (pins the CLI version in its scripts).
4. **Respect the contract**: a root element with `data-composition-id`, `data-start`,
   `data-duration`, `data-width`, `data-height`; timed children carry `data-start`,
   `data-duration`, `data-track-index`; `data-no-timeline` only for a static composition.
5. **One timeline per composition**, paused, registered on `window.__timelines[<id>]` — the id
   string must match `data-composition-id` exactly.
6. **Loop in this order**: `check` → `preview` → `snapshot` → `render`. Never render what the
   user has not seen in the preview.
7. **Keep the version pinned** by `package.json` overrides inside its own scripts; a bare global
   `hyperframes` and an `npx` run can be different versions.
8. **Report the project path**, the loop you ran, and anything `doctor` still flags.

## Pitfalls

- **`unzip` missing** → the managed Chrome cannot be extracted; renders die before capture with
  an archive error. Install it once.
- **`init` without `--skip-skills`** writes skills into your home directory for every project.
- **Editing `meta.json`** does not rename the composition; `data-composition-id` and the
  `window.__timelines` key are what bind them.
- **Mismatched id**: a timeline registered under `main` on a composition called `intro` never
  seeks, so nothing animates and `check` still passes.
- **No explicit `data-duration`**: the length is inferred from timelines and media, which
  changes when you add a clip. Set it on the root.
- **Rendering while the preview holds the port** is fine, but two `render` runs at once fight
  over the frames cache.
- **`npx hyperframes` inside a project with its own `node_modules`** uses the project copy; that
  is correct, and it is why `package.json` pins the version.

## Verification

```text
npx hyperframes doctor && npx hyperframes check && npx hyperframes lint
```

`doctor` shows no ✗, `check` prints `◇ Check passed` and writes a report under
`.hyperframes/artifacts/checks/`, and `lint` reports 0 errors, 0 warnings.
