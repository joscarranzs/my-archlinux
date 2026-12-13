#!/usr/bin/env bash
# Install the Ocaso SDDM theme from this repo and (optionally) make it the
# greeter's default.
#
#   sudo scripts/sddm/install-theme.sh              install only
#   sudo scripts/sddm/install-theme.sh --activate   install and select it
#   sudo scripts/sddm/install-theme.sh --revert     go back to the arch theme
#
# The theme cannot be symlinked out of ~/.dotfiles: $HOME is 0700 and the
# greeter runs as the `sddm` user, so it would not be able to read a single
# file. The copy under /usr/share/sddm/themes is the build artifact; the repo
# stays the source.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
THEME_SRC="$REPO/config/sddm/themes/ocaso"
THEME_DST="/usr/share/sddm/themes/ocaso"
CONF="/etc/sddm.conf.d/30-theme.conf"
# Not $HOME: this script runs under sudo, where HOME points at root's home and
# the Inter files installed for the session would be invisible.
FONT_SRC="$(getent passwd "${SUDO_USER:-joscarranzs}" | cut -d: -f6)/.local/share/fonts/inter"
FONT_DST="/usr/share/fonts/TTF/inter"

if [ "$(id -u)" -ne 0 ]; then
    echo "needs root: sudo $0 $*" >&2
    exit 1
fi

if [ "${1:-}" = "--revert" ]; then
    sed -i 's/^Current=.*/Current=arch/' "$CONF"
    echo "greeter theme: $(grep '^Current=' "$CONF") (arch stays installed as the fallback)"
    exit 0
fi

if [ ! -f "$THEME_SRC/Main.qml" ]; then
    echo "missing theme source: $THEME_SRC" >&2
    exit 1
fi

# cp -a, not rsync: rsync is not installed on this box, and an install that
# depends on it is an install that fails at the login manager.
rm -rf "$THEME_DST"
cp -a "$THEME_SRC" "$THEME_DST"
# cp -a keeps the repo's ownership, and the repo belongs to the desktop user:
# a greeter QML writable by that user is a password-capture path into any
# account, root included. The stock themes are root:root and so is this one.
chown -R root:root "$THEME_DST"
chmod -R a+rX "$THEME_DST"
echo "installed: $THEME_DST ($(ls "$THEME_DST" | tr '\n' ' '))"

# Inter lives under $HOME for the session, which the greeter cannot read.
if [ -d "$FONT_SRC" ]; then
    install -d "$FONT_DST"
    install -m 644 "$FONT_SRC"/*.ttf "$FONT_DST"/
    fc-cache -f "$FONT_DST" >/dev/null
    echo "fonts: $(ls "$FONT_DST" | tr '\n' ' ')"
fi

if [ "${1:-}" = "--activate" ]; then
    # The backup must NOT live in /etc/sddm.conf.d: SDDM reads every file in that
    # directory, and a copy named 30-theme.conf.bak sorts after 30-theme.conf and
    # wins, which pins the greeter to the theme the backup still names.
    install -d /etc/sddm-backups
    cp -n "$CONF" "/etc/sddm-backups/30-theme.conf.$(date +%F-%H%M)" 2>/dev/null || true
    sed -i 's/^Current=.*/Current=ocaso/' "$CONF"
    echo "greeter theme: $(grep '^Current=' "$CONF")"
    echo "rollback: sudo $0 --revert"
fi
