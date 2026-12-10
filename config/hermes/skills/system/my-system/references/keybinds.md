# Keybinds

`mainMod = SUPER`, defined in `~/.dotfiles/config/hypr/hyprland.lua`. No `XF86*` media keys are
bound there — the panels own volume/brightness, and those keys are not wired at the compositor.

## Launch

| Bind | Action |
|---|---|
| `SUPER + RETURN` | kitty |
| `SUPER + CTRL + RETURN` | kitty running `herdr` |
| `SUPER + E` | nautilus `--new-window` |
| `SUPER + B` | chromium |
| `SUPER + SPACE` | Quickshell launcher |
| `SUPER + SHIFT + W` | web-app panel |
| `SUPER + C` | calendar panel |
| `SUPER + N` | wifi panel |
| `SUPER + T` | token/spend panel |
| `SUPER + P` | battery panel |
| `SUPER + SHIFT + B` | brightness panel |
| `SUPER + SHIFT + M` | monitor panel (external outputs only) |
| `PRINT` / `F12` | `omasnap` region/window/output capture + annotation |

## Windows and workspaces

| Bind | Action |
|---|---|
| `SUPER + Q` | close window |
| `SUPER + V` | toggle float |
| `SUPER + F` | fullscreen |
| `SUPER + ←↑→↓` | focus direction |
| `SUPER + SHIFT + ←/→` | swap column |
| `SUPER + 1..5` | focus workspace 1–5 (only 5 exist) |
| `SUPER + SHIFT + 1..5` | move window to workspace 1–5 |
| `SUPER + M`, `SUPER + BACKSPACE` | exit Hyprland |
| `SUPER + CTRL + L` | lock (Quickshell lockscreen via `lockscreen.sh`) |
| lid close (`switch:on:Lid Switch`) | lock → wait for lock surface → suspend — **dead: lid is broken** |
