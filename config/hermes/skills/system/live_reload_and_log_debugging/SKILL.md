---
name: live_reload_and_log_debugging
description: Use when a QML or Hyprland config fails to load.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Quickshell, QML, Logs, Debugging]
    category: system
    requires_toolsets: [terminal, file]
---

# Live reload and log debugging

Captures why a config change did not take effect: QML errors from an isolated Quickshell
instance, Hyprland syntax errors from `hyprctl configerrors`, and the journal lines that a
silent failure hides behind. Read-only until the cause is known.

## When to Use

- "lo cambié y no pasó nada", "el panel está en blanco", "hyprland no arranca"
- After any edit to a `.qml`, `hyprland.lua`, a satellite `.lua` or a generated theme file.
- A panel starts and exits immediately with no visible message.
- A user unit keeps restarting and the feature it provides is missing.

## Prerequisites

- `quickshell`, `hyprctl`, `journalctl` (installed). `qmllint`/`qmlformat` are **not** on this
  box — `quickshell -p` is the compiler you have.
- The failing artifact's path and the moment it broke (a timestamp narrows the journal).

## How to Run

```text
/live-reload-and-log-debugging the launcher panel exits as soon as it starts
```

## Quick Reference

| Symptom | First command |
|---|---|
| QML syntax error | `quickshell -p <panel>/test.qml` (stderr) |
| Panel blank, no error | run it, then read `quickshell` stderr with `2>&1 \| head -40` |
| Hyprland config error | `hyprctl configerrors` |
| No effect after edit | `hyprctl reload` then `journalctl --user -b -n 80` |
| Lua satellite failed | `journalctl --user -b \| rg '<name>\.lua failed'` |
| Unit flapping | `systemctl --user status <unit> --no-pager; journalctl --user -u <unit> -n 50` |
| Which file is loaded | `readlink -f <path>; test -L <path> && echo "symlink"` |
| Live process | `pgrep -af quickshell` |

## Procedure

1. **Confirm which file the running process reads.** A symlinked or generated path is the
   usual reason an edit did nothing: `readlink -f`, `test -L`, and check mtime.
2. **Reproduce in isolation.** `quickshell -p <panel>/test.qml` runs the panel without
   layer-shell; QML errors land on stderr with file:line. Fix the first error only — later
   ones are often cascades.
3. **Validate Hyprland separately**: `hyprctl configerrors` (one line per error, empty is
   good). Lua satellites return errors through the `load()` wrapper: `journalctl --user -b 
   | rg 'failed:'`.
4. **Reload, do not restart the session**, for compositor changes:
   `hyprctl reload`. If the surface is a panel, restart that panel's script/unit, not the
   compositor.
5. **Read the journal with a time window**, not the whole boot: `journalctl --user --since
   "5 min ago" --no-pager`. Grep for the config file name, not for "error".
6. **Check the process reality**: `pgrep -af quickshell` shows how many instances are alive;
   a stale one from a previous test keeps repainting the old UI and hides your fix.
7. **Bisect the change** when the cause is not obvious: revert the last edit (`git -C
   ~/.dotfiles stash`), reload, confirm the symptom disappears, then reintroduce half. Do not
   guess at three fixes at once.
8. **Record the evidence** in the report: command, exact stderr line, file:line, and the fix.
   "Restart it and it worked" is not a diagnosis.

## Pitfalls

- **Testing the wrong file** because a symlink, a generated file, or a second copy exists.
- **Two Quickshell instances**: the old one holds the layer surface; the new one exits with
  "namespace already taken" or draws nothing.
- **`hyprctl reload` swallowing Lua errors**: they go to the compositor's stderr/journal, not
  to the terminal you ran it from.
- **Fixing the cascade**: QML reports one root error then a dozen derived ones; fix the first.
- **`journalctl` without `--user`** for desktop units, which reads the system journal and
  finds nothing.
- **Restarting the whole session** for a panel change, losing the reproduction state.
- **Assuming the theme is the problem** when the panel binds a property that no longer exists
  — that is a QML error, not a palette one.

## Verification

```text
quickshell -p ~/.config/quickshell/<panel>/test.qml 2>&1 | head -20 ; hyprctl configerrors
```

`quickshell` prints `Configuration Loaded` with no `QML` error lines, `configerrors` is empty,
and exactly one panel instance is running.
