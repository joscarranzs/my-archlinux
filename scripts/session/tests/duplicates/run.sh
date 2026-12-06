#!/usr/bin/env bash
# Assert that the deliberately duplicated singletons are still the same code.
#
# Quickshell does not register a symlinked singleton in a directory's synthetic
# qmldir ("NetworkState is not defined"), so four services exist twice: once for
# the bar, once for the panel that owns them. The copy is enforced by a comment
# asking the next person to copy the file over, which is not an enforcement at
# all: the battery glyph had already drifted to a different palette role and
# nothing noticed.
#
# This suite compares each pair with comments and blank lines stripped, so the
# per-copy header can differ (it says which direction the copy goes) while the
# code cannot. Run it after touching any of the eight files.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(git -C "$HERE" rev-parse --show-toplevel)"
QS="${REPO}/config/quickshell"

pairs=(
	"bar/services/AudioOutput.qml volume/services/AudioOutput.qml"
	"bar/services/BatteryState.qml battery/services/BatteryState.qml"
	"bar/services/Brightness.qml brightness/services/Brightness.qml"
	"bar/services/NetworkState.qml wifi/services/NetworkState.qml"
)

strip() {
	# Code only: full-line comments, inline comments after code, blank lines.
	sed -e 's|[[:space:]]*//.*$||' -e '/^[[:space:]]*$/d' "$1"
}

status=0
for pair in "${pairs[@]}"; do
	set -- $pair
	a="${QS}/$1"
	b="${QS}/$2"
	name="$(basename "$1" .qml)"

	if [ ! -f "$a" ] || [ ! -f "$b" ]; then
		printf 'FAIL %-14s missing file (%s | %s)\n' "$name" "$1" "$2"
		status=1
		continue
	fi

	if diff -q <(strip "$a") <(strip "$b") >/dev/null; then
		printf 'PASS %-14s %s == %s\n' "$name" "$1" "$2"
	else
		printf 'FAIL %-14s %s differs from %s\n' "$name" "$1" "$2"
		diff -u <(strip "$a") <(strip "$b") | sed -n '3,40p' | sed 's/^/     /'
		status=1
	fi
done

if [ "$status" = 0 ]; then
	echo "RESULT pass=${#pairs[@]} fail=0"
else
	echo "RESULT fail=1"
fi
exit "$status"
