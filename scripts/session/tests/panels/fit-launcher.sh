#!/usr/bin/env bash
# The launcher at every compositor scale.
#
#   bash scripts/session/tests/panels/fit-launcher.sh
#
# This one is NOT offscreen, and cannot be: the launcher is a shell config whose
# plaque lives inside a PanelWindow, and the offscreen platform has no
# wlr-layer-shell backend to build one ("No PanelWindow backend loaded"). The
# other eight plaques are components, so fit-all.sh renders them headless; this
# script runs the real launcher against the session and reads the line its fit
# probe prints.
#
# The probe (`LAUNCHER_FIT=VWxVH` in config/quickshell/launcher/shell.qml) makes
# the plaque measure against that frame instead of the window, prints the numbers
# and quits — so each scale costs about a second of overlay and nothing is left
# behind. Two things are gated: the plaque fits the frame, and the app grid ends
# on a whole row instead of half a tile.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(git -C "$HERE" rev-parse --show-toplevel)"
SHELL_QML="${REPO}/config/quickshell/launcher/shell.qml"

# The session this runs in: a launcher with no compositor is a broken window.
if [[ -z ${WAYLAND_DISPLAY:-} ]]; then
	# shellcheck source=/dev/null
	source "${REPO}/scripts/session/wayland-display.sh"
	WAYLAND_DISPLAY="$(wait_for_wayland_display)" || {
		echo "fit-launcher: no Wayland socket — run it inside the session"
		exit 2
	}
	export WAYLAND_DISPLAY
fi

OUTPUT="1920x1080"
if command -v hyprctl >/dev/null 2>&1; then
	live="$(hyprctl -j monitors 2>/dev/null |
		python3 -c 'import json,sys; m=json.load(sys.stdin); print(str(m[0]["width"])+"x"+str(m[0]["height"]))' 2>/dev/null)"
	[ -n "${live:-}" ] && OUTPUT="$live"
fi
OUT_W="${OUTPUT%x*}"
OUT_H="${OUTPUT#*x}"

SCALES=(1.5 1.75 2 2.5 3)
status=0
for scale in "${SCALES[@]}"; do
	vw="$(python3 -c "print(int(${OUT_W}/${scale}))")"
	vh="$(python3 -c "print(int(${OUT_H}/${scale}))")"
	out="$(LAUNCHER_FIT="${vw}x${vh}" timeout 30 quickshell -p "$SHELL_QML" 2>&1 |
		sed 's/\x1b\[[0-9;]*m//g')"
	fit="$(echo "$out" | grep -E 'FIT launcher')"
	if [ -z "$fit" ]; then
		echo "FAIL launcher@${scale}: no FIT line"
		echo "$out" | grep -E 'ERROR|Cannot|ReferenceError' | head -3
		status=1
		continue
	fi
	echo "   $(echo "$fit" | sed 's/.*FIT launcher //')"
	case "$fit" in
		*"overflowW=0 overflowH=0"*) ;;
		*) echo "FAIL launcher@${scale}: the plaque is bigger than the frame"; status=1 ;;
	esac
	case "$fit" in
		*"wholeRows=1"*) ;;
		*) echo "FAIL launcher@${scale}: the grid ends on a partial row"; status=1 ;;
	esac
done

exit "$status"
