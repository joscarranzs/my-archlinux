#!/usr/bin/env bash
# Leave the network boot path coherent before rebooting.
#
# What it fixes: NetworkManager can carry a drop-in that starts it after iwd and,
# worse, drags iwd along (`After=iwd.service` + `Wants=iwd.service`). With the
# wpa_supplicant backend that puts iwd and wpa_supplicant fighting over the same
# interface on every boot. The iwd backend test scripts wrote it; it is surplus on
# a system that already runs wpa_supplicant.
#
# It does not touch the current connection: only boot-time configuration files.
#
# Uso: sudo wifi-boot-fix.sh [--dry-run]
set -uo pipefail

readonly DROPIN_DIR=/etc/systemd/system/NetworkManager.service.d
readonly DROPIN=$DROPIN_DIR/10-after-iwd.conf
readonly NETWORKD_WLAN=/etc/systemd/network/20-wlan.network
readonly NM_CONF=/etc/NetworkManager/conf.d/wifi-backend.conf

DRY_RUN=0
[ "${1:-}" = "--dry-run" ] && DRY_RUN=1

say() { printf '\n== %s\n' "$*"; }
info() { printf '   %s\n' "$*"; }
fail=0
check() { # check <description> <already evaluated condition: ok/ko>
	if [ "$2" = "ok" ]; then info "✔ $1"; else info "✘ $1"; fail=$((fail + 1)); fi
}

if [ "$DRY_RUN" = "1" ]; then
	say "dry run — nothing will be changed"
	if [ -f "$DROPIN" ]; then
		info "would remove $DROPIN ($(systemctl show NetworkManager -p Wants -p After | tr ' ' '\n' | grep -c iwd) references to iwd)"
	else
		info "the drop-in is not there"
	fi
	exit 0
fi

[ "$(id -u)" = "0" ] || { echo "run: sudo $0" >&2; exit 1; }

say "removing the drop-in that drags iwd into boot"
if [ -f "$DROPIN" ]; then
	rm -f "$DROPIN"
	info "borrado $DROPIN"
	rmdir "$DROPIN_DIR" 2>/dev/null && info "empty directory removed"
else
	info "it was not there"
fi
systemctl daemon-reload

say "checking the boot path"
check "NetworkManager backend is wpa_supplicant" \
	"$([ "$(grep -E '^wifi\.backend=' "$NM_CONF" 2>/dev/null | cut -d= -f2)" = "wpa_supplicant" ] && echo ok || echo ko)"
check "NetworkManager no longer mentions iwd (Wants/After)" \
	"$([ "$(systemctl show NetworkManager -p Wants -p After | tr ' ' '\n' | grep -c iwd)" = "0" ] && echo ok || echo ko)"
check "iwd disabled (does not start on its own)" \
	"$([ "$(systemctl is-enabled iwd 2>&1)" = "disabled" ] && echo ok || echo ko)"
check "NetworkManager habilitado" \
	"$([ "$(systemctl is-enabled NetworkManager 2>&1)" = "enabled" ] && echo ok || echo ko)"
check "wpa_supplicant habilitado" \
	"$([ "$(systemctl is-enabled wpa_supplicant 2>&1)" = "enabled" ] && echo ok || echo ko)"
check "systemd-networkd has no profile for wlan" \
	"$([ ! -f "$NETWORKD_WLAN" ] && echo ok || echo ko)"
psk=$(nmcli -f 802-11-wireless-security.psk connection show LIB-2396867-5GHz 2>/dev/null | grep -c '<hidden>')
check "the profile still carries the password" "$([ "$psk" -ge 1 ] && echo ok || echo ko)"
check "the profile has autoconnect" \
	"$([ "$(nmcli -g connection.autoconnect connection show LIB-2396867-5GHz 2>/dev/null)" = "yes" ] && echo ok || echo ko)"

if [ "$fail" = "0" ]; then
	printf '\n   ✔ coherent boot path: NetworkManager + wpa_supplicant, no iwd in between\n\n'
	exit 0
fi
printf '\n   ✘ %s check(s) failed: do not reboot yet\n\n' "$fail"
exit 2
