#!/usr/bin/env bash
# Run the monitor panel, and optionally raise it.
#
#   monitor.sh          start it if it is not running (session exec line)
#   monitor.sh open     start it if needed, then open
#   monitor.sh close    start it if needed, then close
#   monitor.sh toggle   start it if needed, then toggle
#
# The panel is a long-lived overlay that starts hidden, like the launcher and the
# calendar: the bar's glyph has to reach a process that already exists.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$DIR/wayland-display.sh"
cd "$HOME"

CONFIG="monitor"

running() {
    qs ipc -c "$CONFIG" show >/dev/null 2>&1
}

if ! running; then
    WAYLAND_DISPLAY=$(wait_for_wayland_display)
    export WAYLAND_DISPLAY
    # A surface that fails to load must leave evidence: /dev/null kept the
# "Not ready to accept queries yet" state undiagnosable after a hot reload.
LOG="$HOME/.local/state/quickshell-$CONFIG.log"
mkdir -p "$(dirname "$LOG")"
[ -f "$LOG" ] && [ "$(stat -c%s "$LOG")" -gt 1048576 ] && : > "$LOG"
setsid quickshell -c "$CONFIG" >>"$LOG" 2>&1 < /dev/null &
    for _ in $(seq 1 40); do
        running && break
        sleep 0.05
    done
fi

case "${1:-}" in
    open)   qs ipc -c "$CONFIG" call monitor open ;;
    close)  qs ipc -c "$CONFIG" call monitor close ;;
    toggle) qs ipc -c "$CONFIG" call monitor toggle ;;
esac
