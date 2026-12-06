#!/usr/bin/env bash
# Every plaque at every compositor scale, offscreen.
#
#   bash scripts/session/tests/panels/fit-all.sh
#
# A scale shrinks the logical screen: 1920x1080 at 1.75x is 1097x617. Each panel
# is rendered at each of those viewports with `availableWidth/availableHeight`
# injected the way its shell does it, and the run fails when a plaque is wider or
# taller than the frame it was given. The harness prints one FIT line per run and
# one SCROLL line per scrolling stack, so a clamped plaque that lost its scroller
# is visible in the output instead of being mistaken for a pass.
#
# The compositor's own resolution is read when it answers; 1920x1080 is the panel
# this desktop runs on and the fallback for a box with no Hyprland.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(git -C "$HERE" rev-parse --show-toplevel)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

PANELS=(
	"tokens:TokensPanel"
	"kanban:KanbanPanel"
	"monitor:MonitorPanel"
	"calendar:CalendarPanel"
	"wifi:WifiPanel"
	"volume:VolumePanel"
	"brightness:BrightnessPanel"
	"battery:BatteryPanel"
	"power:PowerPanel"
)

# The output's own pixel size: the frame every plaque is measured against.
OUTPUT="1920x1080"
if command -v hyprctl >/dev/null 2>&1; then
	live="$(hyprctl -j monitors 2>/dev/null |
		python3 -c 'import json,sys; m=json.load(sys.stdin); print(str(m[0]["width"])+"x"+str(m[0]["height"]))' 2>/dev/null)"
	[ -n "${live:-}" ] && OUTPUT="$live"
fi
OUT_W="${OUTPUT%x*}"
OUT_H="${OUTPUT#*x}"

# The steps the panel offers, plus the tightest one Hyprland accepts.
SCALES=(1.5 1.75 2 2.5 3)

status=0
for entry in "${PANELS[@]}"; do
	dir="${entry%%:*}"
	component="${entry##*:}"
	url="file://${REPO}/config/quickshell/${dir}"
	# The calendar lays out its month from injected cells: an empty model would
	# measure a grid the desktop never draws.
	cells=""
	[ "$dir" = "calendar" ] && cells="42"
	sed -e "s|@URL@|${url}|g" -e "s|@PANEL@|${component}|g" \
		"$HERE/fit-test.qml" >"$TMP/${dir}.qml"
	for scale in "${SCALES[@]}"; do
		vw="$(python3 -c "print(int(${OUT_W}/${scale}))")"
		vh="$(python3 -c "print(int(${OUT_H}/${scale}))")"
		out="$(cd "$TMP" && VW="$vw" VH="$vh" TAG="${dir}@${scale}" CELLS="$cells" \
			QT_QPA_PLATFORM=offscreen timeout 60 quickshell -p "${dir}.qml" 2>&1 |
			sed 's/\x1b\[[0-9;]*m//g')"
		fit="$(echo "$out" | grep -E 'FIT ') "
		if [ -z "$fit" ]; then
			echo "FAIL ${dir}@${scale}: no FIT line - the harness died"
			echo "$out" | grep -E 'ERROR|is not a type|Cannot assign' | head -3
			status=1
			continue
		fi
		case "$fit" in
			*"overflowW=0 overflowH=0"*) ;;
			*)
				echo "FAIL ${dir}@${scale}: $(echo "$fit" | sed 's/.*FIT //')"
				status=1
				;;
		esac
		# A clamped plaque must keep its content reachable: the scroller it owns
		# has to be shorter than what it holds, never clipped shut.
		echo "$fit" | sed 's/.*FIT /   /'
		echo "$out" | grep -E 'SCROLL ' | sed 's/.*SCROLL /      /'
		echo "$out" | grep -qE 'Cannot assign|is not a type' && {
			echo "FAIL ${dir}@${scale}: the panel refuses the viewport hook"
			status=1
		}
	done
done

exit "$status"
