#!/usr/bin/env bash
# Paint the desktop with the palette's wallpaper.
#
# Safe to run twice: Hyprland re-runs every exec line on `hyprctl reload`, so the
# guard keeps a reload from stacking a second background layer on the first.
set -euo pipefail

source "$(dirname "${BASH_SOURCE[0]}")/wayland-display.sh"

SHELL_QML="${HOME}/.config/quickshell/wallpaper/shell.qml"

if pgrep -f "quickshell.*${SHELL_QML}" >/dev/null 2>&1; then
    exit 0
fi

if ! WAYLAND_DISPLAY=$(wait_for_wayland_display); then
    echo "wallpaper: no Wayland socket found" >&2
    exit 1
fi
export WAYLAND_DISPLAY

exec quickshell -p "$SHELL_QML"
