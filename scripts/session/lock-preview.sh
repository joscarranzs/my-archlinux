#!/usr/bin/env bash
# Show the lock preview for three seconds, capture it, kill it. The surface never
# takes the keyboard, and the window never outlives this script.
set -uo pipefail

qs -p "$HOME/.config/quickshell/lock/preview.qml" >/dev/null 2>&1 &
pid=$!
sleep 3
grim "${1:-/tmp/lock_preview.png}"
kill "$pid" 2>/dev/null
wait "$pid" 2>/dev/null
echo "captured ${1:-/tmp/lock_preview.png}"
