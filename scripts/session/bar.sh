#!/usr/bin/env bash
# The top bar: one Quickshell config, started once per session.
#
# Guarded because Hyprland re-runs every exec line on `hyprctl reload`, and a
# second bar would stack a second layer strip on the first.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$DIR/wayland-display.sh"
cd "$HOME"

CONFIG="bar"

if qs ipc -c "$CONFIG" show >/dev/null 2>&1; then
    exit 0
fi

WAYLAND_DISPLAY=$(wait_for_wayland_display)
export WAYLAND_DISPLAY

# Detached, not `exec`: started by hand the bar would die with the shell that
# ran this, and the session's exec line has to outlive its own invocation.
setsid quickshell -c "$CONFIG" >/dev/null 2>&1 < /dev/null &
