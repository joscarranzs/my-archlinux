---
name: wayland_desktop_optimization
description: Use when reducing latency or CPU/GPU/memory on Wayland.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: system
    tags: [Hyprland, Quickshell, Performance, Systemd, Wayland]
    related_skills: [hyprland_config_engineering, quickshell_qml_development, arch_system_rollback_validation]
---

# Wayland Desktop Optimization

Reduces latency, CPU/GPU load and memory on this Hyprland 0.57.2 + Quickshell 0.3.2 desktop by measuring first, then tuning compositor options, shell widgets and systemd user units one change at a time. Box: 4 cores, Intel UHD Graphics (CometLake-U iGPU, no discrete GPU); `powertop`, `btop`, `nvtop` and `perf` are not installed.

## When to Use

- High idle CPU/GPU, fan noise, input lag, slow user startup or memory pressure.
- User asks to optimize the desktop or a user service is hogging resources.
- After a new panel, script or service regressed responsiveness.

Don't use for: coding-level speedups (`code_optimization`); tuning blind without a target.

## Prerequisites

`hyprctl`, `systemctl --user`, `journalctl --user`, `systemd-analyze --user`, `ps`; check external tools with `command -v` and ask before installing any. Have the rollback path ready for config edits (`arch_system_rollback_validation`).

## How to Run

Budget → baseline → attribute → change one variable → re-measure → keep or revert → record. Option notes in `references/perf-playbook.md`; numbers in `templates/perf-log.md`.

## Procedure

1. **Set the budget.** A number: idle CPU %, RSS of the shell, input-to-paint latency, cold user start time. Without a target there is no stopping point.
2. **Baseline everything.** `systemd-analyze --user blame` (this box: `xdg-desktop-portal` ≈ 756 ms is top), `systemctl --user list-units --type=service --state=running`, `ps -eo pid,comm,%cpu,%mem --sort=-%cpu | head -15`, `free -h`, `hyprctl version`, `hyprctl systeminfo`. Record date, uptime and workload.
3. **Read the compositor options that exist.** `hyprctl getoption animations:enabled`, `misc:vrr`, `render:direct_scanout`, `decoration:shadow:enabled`, `general:allow_tearing`. Do not guess names: `misc:vfr` does not exist on 0.57; `misc:vrr` is an int. Test transient values with `hyprctl eval 'hl.config({ ... })'` (lost on reload) before editing config.
4. **Cut the expensive visual features first.** On this Intel iGPU: `render.direct_scanout` avoids a copy for fullscreen, VRR (try `2` fullscreen-only per the 0.57 FAQ, budget permitting) and disabling blur/shadows/animations usually outweigh micro-tweaks. Keep the desktop's design language: confirm visual regressions against the theme's intent before keeping them.
5. **Attribute scripts before blaming the compositor.** Idle CPU spikes often come from polling helpers. Inspect the top processes (Python/Bash session helpers, `quickshell`, `qs`), and for Quickshell follow the FAQ: one process for all widgets, `Loader`/`LazyLoader` for hidden panels, avoid a `Process` per widget, suspend timers when panels are closed.
6. **Trim systemd user units.** `systemd-analyze --user blame`, `systemd-analyze --user critical-chain`, `systemctl --user --failed`, `systemctl --user list-units --all` (transient `systemd-run` units included). Disable units that are not needed with `systemctl --user disable --now <unit>`; never kill transient helpers another surface owns.
7. **Re-measure the same workload after each change.** Keep only changes that beat noise; report trade-offs (CPU down, latency up). Revert the rest. `journalctl --user -b -p err` and system journal must stay clean.
8. **Record.** Fill `templates/perf-log.md`: baseline, change, after, verdict. Fold accepted changes into the config, not into one-off `eval` calls.

## Pitfalls

- Never optimize from reading: one top process explains most "compositor lag" — measure it.
- Option names differ per Hyprland release; check with `hyprctl getoption <category:option>` before editing.
- `hyprctl eval` applies until the next reload; make accepted values permanent in `hyprland.lua` or the theme JSON.
- Disabling animations or shadows changes the design; ask if the visual regression is acceptable.
- Quickshell per-widget processes waste memory: one process, loaders for hidden UI.
- `systemd --user` managers are per-user, not per-session; killing a unit can take down surfaces other components expect.
- Don't install tuning tools (`powertop`, `perf`, ...) or change scheduler/governor settings without telling the user.

## Verification

Baseline and after numbers on the same workload meet the budget in `templates/perf-log.md`, the compositor and shell reload cleanly, `journalctl --user -b -p err` has no new errors, and every kept change shows a measured gain.
