---
name: wayland_and_hardware_probing
description: Use when probing monitors, GPU, sockets or user units.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Wayland, Hardware, Hyprland, Diagnostics]
    category: system
    requires_toolsets: [terminal, file]
---

# Wayland and hardware probing

Collects what the running session actually is — monitor topology, GPU and DRM/GBM environment,
user units, IPC sockets, installed packages — in one pass and as JSON. Read-only. It does not
change configuration; `dotfile_architecture_auditing` maps the files that would be changed.

## When to Use

- "qué monitores/GPU tengo", "por qué no arranca Hyprland", "revisa el sistema"
- Before any Hyprland or theme change, to know the target hardware.
- A script works in a terminal but not in a hotkey (environment difference).
- Something broke after a package update and the versions matter.

## Prerequisites

- A live Wayland session for the `hyprctl` part; outside it, every call fails with
  "Couldn't connect to Hyprland" — that is the environment, not the config.
- `hyprctl`, `lspci`, `systemctl`, `pacman`, `jq` (all installed here).

## How to Run

```text
/wayland-and-hardware-probing snapshot the session before I touch the theme pipeline
```

## Quick Reference

| Fact | Command |
|---|---|
| Monitors + modes | `hyprctl monitors -j \| jq '.[] \| {name,width,height,refreshRate,scale}'` |
| Compositor build | `hyprctl version` |
| Instances | `hyprctl instances -j` |
| GPU | `lspci -k \| rg -A3 'VGA\|3D'` |
| DRM nodes | `ls -l /dev/dri/` |
| Session env | `env \| rg 'WAYLAND_DISPLAY\|XDG_SESSION_TYPE\|HYPRLAND_INSTANCE_SIGNATURE\|DRM\|GBM'` |
| User units | `systemctl --user --failed --no-pager` |
| Sockets | `ls -l "$XDG_RUNTIME_DIR" \| rg 'wayland\|hyprland\|pipewire\|pulse'` |
| Packages | `pacman -Q \| wc -l`; AUR/foreign: `pacman -Qm` |
| Hyprland packages | `pacman -Qs 'hyprland\|aquamarine\|hypr'` |

## Procedure

1. **Run `scripts/probe.py`** for the whole snapshot in one JSON (`--json`) or the human
   summary; it skips the sections that are unavailable instead of failing.
2. **Check the monitor topology first**: names, resolution, scale, refresh rate, and which
   workspace is active where. A second monitor that appears at the wrong scale is a
   configuration problem, not a bug.
3. **Identify the GPU path**: `lspci` vendor, `/dev/dri/renderD*` presence, and whether the
   session runs on a dGPU or the iGPU. On this box there is only an Intel iGPU (CometLake-U,
   2.6 GB shared) — NVIDIA-specific variables are irrelevant and mention of them is noise.
4. **Read the environment inside the session**, not from a non-graphical shell: `WAYLAND_DISPLAY`,
   `XDG_SESSION_TYPE=wayland`, `HYPRLAND_INSTANCE_SIGNATURE`. A missing signature is why
   `hyprctl` cannot connect.
5. **List user units and failed ones**: the interesting output is `systemctl --user --failed`,
   plus the units that own this desktop (`hermes-gateway`, `hypridle`, `pipewire`).
6. **Enumerate IPC sockets**: `$XDG_RUNTIME_DIR` holds the Wayland socket, Hyprland's request
   socket, PipeWire and PulseAudio. A missing socket explains a dead panel.
7. **Record package versions** for the stack you are about to touch: `pacman -Q hyprland
   aquamarine quickshell` and `pacman -Qm` for AUR/`-git` packages, whose versions drift.
8. **Hand the snapshot to the next skill** (`dotfile_architecture_auditing`) instead of
   re-probing; and note the timestamp, because hardware facts change with a reboot.

## Pitfalls

- **`hyprctl` from outside the session** (another TTY, cron, a systemd unit without the
  env): it cannot connect. Not a config error.
- **Trusting `hyprctl keyword` on this box.** The config is Lua here; `hyprctl keyword`
  answers "unknown request". Use `hyprctl eval '...'` or edit `hyprland.lua`.
- **Reading `/sys` for battery or brightness**: `BAT1` publishes no `power_now`, so upower is
  the source; brightness goes through logind, `brightnessctl` is not installed.
- **Counting packages as a health metric.** `pacman -Qm` (foreign) and version mismatches are
  what break `-git` stacks.
- **Probing on a machine with a broken lid** and assuming suspend-on-lid works: here the lid
  switch never fires, and logind is configured to ignore it.
- **Running this under `sudo`**: it reports root's environment, not the session's.

## Verification

```text
python3 <skill_dir>/scripts/probe.py --json \| jq -r '.monitors[].name, .session.display, .units.failed'
```

Prints at least one monitor, `wayland` as the session type, and a failed-unit list (empty is a
valid answer). If `monitors` is empty, you were not inside the session.
