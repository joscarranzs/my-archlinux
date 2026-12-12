#!/usr/bin/env bash
# Run the bluetooth surface (panel + toast), and optionally raise the panel.
#
#   bluetooth.sh          start it if it is not running (session exec line)
#   bluetooth.sh open     start it if needed, then open the panel
#   bluetooth.sh close    start it if needed, then close the panel
#   bluetooth.sh toggle   start it if needed, then toggle the panel
#
# One process owns both windows: the panel is the list, and the toast is the
# confirmation a connection or a failure raises, which has to work while the panel
# is shut.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$DIR/wayland-display.sh"
cd "$HOME"

CONFIG="bluetooth"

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
    open)   qs ipc -c "$CONFIG" call bluetooth open ;;
    close)  qs ipc -c "$CONFIG" call bluetooth close ;;
    toggle) qs ipc -c "$CONFIG" call bluetooth toggle ;;
esac
