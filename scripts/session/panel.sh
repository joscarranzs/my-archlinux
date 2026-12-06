#!/usr/bin/env bash
# Launch one of the Quickshell surfaces on the compositor that started this
# script.
#
# Every panel used to carry its own copy of this file: nine scripts, four
# strings apart. They now share one implementation and the old names are
# symlinks to it, so callers (Hyprland binds, bar clicks) keep working untouched
# and the name of the symlink selects the panel.
#
#   panel.sh <name>       explicit
#   <name>.sh             through the symlink
#
# Two contracts:
#   toggle  the surface behaves like a panel: a second invocation closes the
#           open one instead of stacking another copy. The pid is validated
#           against the command line before it is killed, so a recycled pid
#           cannot take an unrelated process down.
#   plain   the surface is a tool that may be opened again (launcher, web app
#           creator): it only waits for the Wayland socket and execs.
set -euo pipefail

HERE="$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"
source "${HERE}/wayland-display.sh"

name="${1:-$(basename "$0" .sh)}"

case "$name" in
	launcher | webapp) mode=plain ;;
	calendar | brightness | wifi | tokens | battery | monitor | volume | power) mode=toggle ;;
	*)
		echo "panel.sh: unknown surface '${name}'" >&2
		echo "known: launcher webapp calendar brightness wifi tokens battery monitor volume power" >&2
		exit 2
		;;
esac

QML="${HOME}/.config/quickshell/${name}/shell.qml"
if [ ! -f "$QML" ]; then
	echo "${name}: ${QML} is missing" >&2
	exit 1
fi

if [ "$mode" = toggle ]; then
	RUNTIME="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
	LOCK="${RUNTIME}/quickshell-${name}.lock"
	PIDFILE="${RUNTIME}/quickshell-${name}.pid"

	# Held for the lifetime of the renderer: the fd survives the exec below, so
	# the lock releases exactly when the panel dies and a later launch opens it
	# again instead of closing what is no longer there.
	exec 9>"$LOCK"

	if ! flock -n 9; then
		if [ -r "$PIDFILE" ]; then
			pid=$(<"$PIDFILE")
			if [ -r "/proc/${pid}/cmdline" ] &&
				tr '\0' ' ' <"/proc/${pid}/cmdline" | grep -qF "${name}/shell.qml"; then
				kill "$pid" 2>/dev/null || true
			fi
		fi
		exit 0
	fi
fi

if ! WAYLAND_DISPLAY=$(wait_for_wayland_display); then
	echo "${name}: no Wayland socket found" >&2
	exit 1
fi
export WAYLAND_DISPLAY

[ "$mode" = toggle ] && printf '%s\n' "$$" >"$PIDFILE"

exec quickshell -n -p "$QML"
