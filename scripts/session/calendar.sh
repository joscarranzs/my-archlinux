#!/usr/bin/env bash
# Run the calendar surface, and optionally raise it.
#
#   calendar.sh          start it if it is not running (session exec line)
#   calendar.sh toggle   start it if needed, then toggle through IPC
#
# The panel is a long-lived overlay that starts hidden, like the launcher: the
# clock's click has to reach a process that already exists, and a second instance
# per click would stack layer surfaces instead of toggling one.
set -euo pipefail

# No cd: the daemon inherits its working directory from here, and a child that
# resolves a relative path would land in this folder.
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$DIR/wayland-display.sh"
cd "$HOME"

CONFIG="calendar"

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
    # The IPC socket appears a moment after the process; wait for it instead of
    # sleeping a fixed second, so a slow start does not swallow the toggle.
    for _ in $(seq 1 40); do
        running && break
        sleep 0.05
    done
fi

case "${1:-}" in
    open)   qs ipc -c "$CONFIG" call calendar open ;;
    close)  qs ipc -c "$CONFIG" call calendar close ;;
    toggle) qs ipc -c "$CONFIG" call calendar toggle ;;
esac
