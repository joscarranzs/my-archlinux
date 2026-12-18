---
name: hyprland_config_engineering
description: Use when editing Hyprland Lua config, binds or rules.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: system
    tags: [Hyprland, Lua, Configuration, Wayland]
    related_skills: [wayland_desktop_optimization, arch_system_rollback_validation]
---

# Hyprland Config Engineering

Edits and validates the Hyprland 0.57 Lua configuration (`~/.config/hypr/hyprland.lua` plus modules) — monitors, keybinds, window and layer rules, env vars and options — so a reload never lands in a broken session. Hyprland 0.55+ replaced hyprlang `hyprland.conf` with Lua; this box runs 0.57.2 and its `hyprland.lua` loads `monitors`, `theme`, `look` and `animations` from the dotfiles.

## When to Use

- Adding or changing monitors, binds, window/layer rules, env vars or startup commands.
- Fixing a config error popup or a bind/rule that does not apply.
- Migrating old hyprlang snippets to the Lua API.

Don't use for: systemd user services or Quickshell QML (see `quickshell_qml_development`); compositor source changes.

## Prerequisites

`hyprctl version` to match the versioned wiki (`wiki.hypr.land/0.57.0/configuring/core/`), config location (`$XDG_CONFIG_HOME/hypr/hyprland.lua`), `hyprctl configerrors`, `hyprctl reload`, `luac -p` for Lua syntax, stubs at `/usr/share/hypr/stubs` for editor autocompletion. Backup per `arch_system_rollback_validation` before touching a working config.

## How to Run

Edit one module → Lua syntax check → `hyprland --verify-config -c <file>` on a side-effect-free copy → save (auto-reload) or `hyprctl reload` → `hyprctl configerrors` empty → verify binds/rules/options live. API reference in `references/lua-config-reference.md`; smoke config in `templates/test-config.lua`.

## Quick Reference

```lua
hl.config({ general = { layout = "scrolling", gaps_in = 4 }, misc = { vrr = 0 } })
hl.config({ ["render.direct_scanout"] = 1 })
hl.env("GDK_SCALE", "1")
hl.monitor({ output = "eDP-1", mode = "1920x1080@60", position = "auto", scale = 1.5 })
hl.bind("SUPER + RETURN", hl.dsp.exec_cmd("kitty"))
hl.bind("SUPER + Q", hl.dsp.window.close())
hl.bind("SUPER + V", hl.dsp.window.float({ action = "toggle" }))
hl.window_rule({ name = "float-pip", match = { class = "^(mpv)$" }, float = true, center = true })
hl.layer_rule({ name = "no-anim", match = { namespace = "^omasnap$" }, no_anim = true })
hl.curve("standard", { type = "bezier", points = { {0.2, 0.0}, {0.0, 1.0} } })
hl.animation({ leaf = "windowsIn", enabled = true, speed = 2, bezier = "decel", style = "popin 92%" })
hl.on("hyprland.start", function() hl.exec_cmd("wallpaper.sh &"); end)
```

```bash
hyprctl version && hyprctl configerrors && hyprctl binds
hyprctl getoption general:gaps_in
hyprctl eval 'hl.config({ misc = { vrr = 0 } })'   # transient, lost on reload
hyprctl reload config-only                          # skip monitor re-init
```

## Procedure

1. **Read the versioned wiki.** `wiki.hypr.land/0.57.0/configuring/core/`, `.../core/binds/`, `.../core/rules/window-rules/`, `.../core/config-options/`. Do not paste hyprlang syntax (`bind = ...`, `windowrulev2 = ...`): it is not parsed in 0.57.
2. **Edit the owning module.** Monitors in `monitors.lua`, binds/startup in `hyprland.lua`, visuals in the theme JSON that `scripts/theme/apply.py` renders into `theme.lua`/`look.lua`/`animations.lua`. Never hand-edit generated files: they are overwritten on the next theme render.
3. **Check Lua syntax first.** `luac -p <file>`; then `hyprland --verify-config -c <file>` — on a copy without top-level `hl.exec_cmd`/autostart, because verify evaluates the config and spawns those commands (observed on 0.57.2).
4. **Apply and listen.** Saving the file auto-reloads; manual reload is `hyprctl reload` (`config-only` keeps monitors). `hyprctl configerrors` must be empty; a fundamental Lua syntax error makes Hyprland refuse the reload and pop an error.
5. **Monitors.** Query `hyprctl monitors all`; write `hl.monitor({ output, mode, position, scale, transform })` rules per output. At fractional scale set `hl.env("GDK_SCALE", "1")` so XWayland GTK apps do not double-scale; mirror `~/.config/environment.d/` for systemd-started apps.
6. **Binds.** `hl.bind("MOD + KEY", hl.dsp.<dispatcher>(args) [, flags])` or a Lua function that calls `hl.dispatch(...)`. Dispatchers: `hl.dsp.exec_cmd`, `hl.dsp.window.close/float/fullscreen/move/cycle_next/alter_zorder/tag`, `hl.dsp.layout(...)`, `hl.dsp.focus({workspace=i})`, `hl.dsp.exit()`. Verify with `hyprctl binds`. Check script paths and quoting in exec commands.
7. **Window and layer rules.** `hl.window_rule({ name?, match = { ... }, <effects> })` with match props like `class`, `title`, `tag`, `float`, `workspace` and effects like `float`, `center`, `opacity`, `border_size`, `rounding`; named rules return a handle with `set_enabled()`. `hl.layer_rule({...})` targets layer-shell namespaces. Rules apply when the window maps: re-open the client to test, or use `hl.on("window.title", function(w) ...)` for dynamic cases.
8. **Recover and record.** If a reload fails before binds exist, Hyprland registers emergency binds: `SUPER + Q` terminal, `SUPER + R` launcher, `SUPER + M` exit. Fix the file, `hyprctl reload`, confirm `configerrors` empty and the session state intact.

## Pitfalls

- `hyprland --verify-config` is not pure: it evaluates Lua and runs top-level `hl.exec_cmd` (here it launched every session helper script). Verify a copy stripped of execs.
- A missing module in the main config kills the main config; errors inside a `require`d or `pcall(dofile, ...)`-loaded file do not stop the others. The dotfiles `load()` helper prints and continues.
- Runtime type errors (string where a float is expected) keep going and only log; `hyprctl configerrors` is the source of truth, not the absence of a crash.
- `hl.env` only reaches processes spawned after it; already-running apps and the systemd user session need a restart.
- `hyprctl eval` edits vanish at the next reload: use it to test, then put the value in the config.
- Reloading without `config-only` re-applies monitor layout and can move windows.

## Verification

`hyprctl configerrors` is empty after reload, `hyprctl binds` lists the new bind, `hyprctl getoption <category:option>` returns the expected value, and the window/layer rule shows on a freshly opened client.
