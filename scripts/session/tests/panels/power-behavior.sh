#!/usr/bin/env bash
# The power menu's behaviour, offscreen: the list of ends, the cursor and the
# key map. The shared run-all.sh calls this after the entrance runs, because a
# menu of irreversible actions needs more than "it faded in".
#
# Nothing is executed: the plaque raises signals and this harness only records
# them, so pressing every row here ends no session.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(git -C "$HERE" rev-parse --show-toplevel)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

sed -e "s|@URL@|file://${REPO}/config/quickshell/power|g" \
	"$HERE/power-behavior.qml" >"$TMP/power-behavior.qml"

out="$(cd "$TMP" && QT_QPA_PLATFORM=offscreen timeout 60 quickshell -p power-behavior.qml 2>&1 |
	sed 's/\x1b\[[0-9;]*m//g')"

echo "$out" | grep -E 'RESULT pass=|FAIL|TIME OUT|ERROR'

if ! echo "$out" | grep -q 'RESULT pass=[0-9]* fail=0' ||
	echo "$out" | grep -qE 'ERROR|is not a type|Cannot assign|ReferenceError|Failed to load'; then
	exit 1
fi
