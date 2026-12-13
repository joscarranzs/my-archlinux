#!/usr/bin/env bash
# The lock surface, started once per session and left idle until something asks
# it to lock (`qs ipc -c lock call lock lock`).
#
# It is a long-lived process: a lock that spawns on demand cannot paint before
# the compositor hides the session, and the session would show a black frame
# while it starts.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$DIR/wayland-display.sh"
cd "$HOME"

CONFIG="lock"

if qs ipc -c "$CONFIG" show >/dev/null 2>&1; then
    exit 0
fi

WAYLAND_DISPLAY=$(wait_for_wayland_display)
export WAYLAND_DISPLAY

# A lock that goes wrong must leave evidence: /run is wiped by the power cycle a
# bad lock forces, so the greeter's own log is not enough.
LOG="$HOME/.local/state/quickshell-lock.log"
mkdir -p "$(dirname "$LOG")"
setsid quickshell -c "$CONFIG" >>"$LOG" 2>&1 < /dev/null &
