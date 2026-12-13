#!/usr/bin/env bash
# Run the brightness panel, and optionally raise it.
#
#   brightness.sh          start it if it is not running (session exec line)
#   brightness.sh open     start it if needed, then open
#   brightness.sh close    start it if needed, then close
#   brightness.sh toggle   start it if needed, then toggle
#
# The panel is a long-lived overlay that starts hidden, like the launcher and the
# calendar: the bar's glyph has to reach a process that already exists.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$DIR/wayland-display.sh"
cd "$HOME"

CONFIG="brightness"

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
    open)   qs ipc -c "$CONFIG" call brightness open ;;
    close)  qs ipc -c "$CONFIG" call brightness close ;;
    toggle) qs ipc -c "$CONFIG" call brightness toggle ;;
esac
