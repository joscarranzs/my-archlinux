# Hyprland 0.57 Lua config reference

Source of truth: `wiki.hypr.land/0.57.0/configuring/core/` and child pages (`binds/`, `rules/window-rules/`, `config-options/`, `code-snippets/`). Machine: Hyprland 0.57.2, Lua config since 0.55, stubs at `/usr/share/hypr/stubs/hl.meta.lua`.

## How config loads

- File: `$XDG_CONFIG_HOME/hypr/hyprland.lua` (default `~/.config/hypr/hyprland.lua`). Auto-reloads when files change; manual: `hyprctl reload`, `hyprctl reload config-only`.
- Modules: Hyprland's `require("name")` uses isolated scopes; an error in one required file does not stop the others, but `require("nonexistent")` in the main file kills the main config (wrap in `pcall(require, ...)`). `__require` is raw Lua require.
- The dotfiles use a local `load(name)` helper wrapping `pcall(dofile, ...)`: Hyprland does not auto-load `*.lua` from the directory, so every module must be loaded from `hyprland.lua`.
- Generated modules: `theme.lua`, `look.lua`, `animations.lua` come from `scripts/theme/apply.py` (palette/look/motion JSON); edit JSON and regenerate.
- Error behaviour: fundamental Lua syntax error → reload refused; runtime Lua error → file aborts; Hyprland type error → logged, execution continues; async error → notification. Before any bind registers, emergency binds `SUPER+Q` (terminal), `SUPER+R` (hyprlauncher), `SUPER+M` (exit) are registered.
- Autocompletion: `.luarc.json` with `workspace.library = ["/usr/share/hypr/stubs"]`.

## Core functions

| Call | Purpose |
| --- | --- |
| `hl.config({ cat = { opt = val }, ["cat.opt"] = val })` | Set config options (partial updates merge) |
| `hl.env("NAME", "value")` | Export env to processes spawned afterwards |
| `hl.monitor({ output, mode, position, scale, transform })` | Monitor rule; `transform` 1 = 90°, 3 = 270° |
| `hl.bind("MOD + KEY", dispatcher_or_fn [, flags])` | Keybind |
| `hl.dispatch(dispatcher)` | Run a dispatcher (also from functions/events) |
| `hl.window_rule({ name?, match = {...}, <effects> })` | Window rule; returns handle when named |
| `hl.layer_rule({ name?, match = { namespace = ... }, ... })` | Layer rule |
| `hl.curve(name, { type = "bezier", points = {{x,y},{x,y}} })` | Animation curve |
| `hl.animation({ leaf, enabled, speed, bezier, style })` | Per-leaf animation |
| `hl.on(event, fn)` | Event hook, e.g. `"hyprland.start"`, `"window.title"` |
| `hl.exec_cmd(cmd)` | Spawn a command |
| `hl.get_active_window()`, `hl.get_active_workspace()`, `hl.get_workspace(name)` | Runtime lookup |

Dispatchers: `hl.dsp.exec_cmd(cmd)`, `hl.dsp.window.close()`, `.float({ action = "toggle" })`, `.fullscreen()`, `.move({ direction = "left" })`, `.move({ workspace = 2 })`, `.cycle_next()`, `.alter_zorder({ mode = "top" })`, `.tag({ tag = ... })`, `hl.dsp.layout("focus l")`, `hl.dsp.focus({ workspace = 1 })`, `hl.dsp.exit()`.

## Monitors

```lua
hl.monitor({ output = "eDP-1", mode = "1920x1080@60", position = "auto", scale = 1.5 })
hl.monitor({ output = "DP-2", mode = "preferred", position = "auto", scale = 1, transform = 1 })
```

- List outputs and modes: `hyprctl monitors all`.
- Fractional scale + XWayland GTK double-scaling: `hl.env("GDK_SCALE", "1")` before starting apps (mirror in `~/.config/environment.d/wayland.conf` for systemd-started apps).

## Binds

```lua
hl.bind("SUPER + RETURN", hl.dsp.exec_cmd("kitty"))
hl.bind("SUPER + SHIFT + X", function()
    hl.dispatch(hl.dsp.window.float())
end)
```

- Keys: `SUPER`, `SHIFT`, `CTRL`, `ALT`, `PRINT`, `XF86AudioRaiseVolume`, ...
- Flags go in a third table argument (see wiki Binds page).
- Binds that call scripts: use absolute paths or `$HOME`; verify the script exists and is executable.
- `hyprctl binds` lists registered binds with flags.

## Window rules (examples)

```lua
hl.window_rule({
    name = "privacy-browsers-float",
    match = { class = "^(Tor Browser|Mullvad Browser)$" },
    float = true,
    center = true,
    suppress_event = "maximize",
})

local myRule = hl.window_rule({ name = "my-rule", match = { class = "kitty" }, border_size = 5 })
myRule:set_enabled(false)   -- toggle later
```

- Match props: `class`, `title`, `tag`, `float`, `workspace`, ... Effects: `float`, `center`, `opacity = "0.8 override"`, `border_size`, `rounding`, `fullscreen_state`, `suppress_event`, ...
- Rules match when a window is created; re-open the client to test, or use `hl.on("window.title", function(w) ...)` + `hl.dispatch(...)` for dynamic decisions.
- Layer rules: `hl.layer_rule({ name = "...", match = { namespace = "^omasnap$" }, no_anim = true })`.

## Live inspection

```bash
hyprctl version
hyprctl reload | hyprctl reload config-only
hyprctl configerrors
hyprctl getoption general:gaps_in
hyprctl getoption misc:vrr
hyprctl monitors all
hyprctl clients | hyprctl activewindow | hyprctl layers
hyprctl binds
hyprctl eval 'hl.config({ misc = { vrr = 0 } })'   # transient until reload
```

Option names must exist in this release: `misc:vfr` does not, `misc:vrr` (int), `render:direct_scanout` (int), `decoration:shadow:enabled` (bool), `general:allow_tearing` (bool) do. Check with `hyprctl getoption <cat:opt>` before writing.

## Validate before loading

```bash
luac -p ~/.config/hypr/hyprland.lua        # Lua syntax only
hyprland --verify-config -c /path/to/copy.lua
# Caution: --verify-config evaluates Lua and runs top-level hl.exec_cmd; use a copy without exec side effects
```
