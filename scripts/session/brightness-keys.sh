#!/usr/bin/env bash
# The brightness keys: change the panel's backlight and raise the brightness capsule.
#
#   brightness-keys.sh up      brightness + one step
#   brightness-keys.sh down    brightness - one step
#
# The step, the floor and the capsule's timing live in the theme; this script only
# makes sure the surface is up and forwards the key. Starting it hidden here means
# the first keypress of the session does not pay a cold start.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$DIR/wayland-display.sh"
cd "$HOME"

CONFIG="brightness-osd"

running() {
    qs ipc -c "$CONFIG" show >/dev/null 2>&1
}

if ! running; then
    WAYLAND_DISPLAY=$(wait_for_wayland_display)
    export WAYLAND_DISPLAY
    setsid quickshell -c "$CONFIG" >/dev/null 2>&1 < /dev/null &
    for _ in $(seq 1 40); do
        running && break
        sleep 0.05
    done
fi

case "${1:-}" in
    up)   qs ipc -c "$CONFIG" call brightness-osd up ;;
    down) qs ipc -c "$CONFIG" call brightness-osd down ;;
esac
