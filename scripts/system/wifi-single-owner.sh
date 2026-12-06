#!/usr/bin/env bash
# Leave wlan0 with ONE owner: NetworkManager, wpa_supplicant as its backend.
#
# The state this script fixes (measured on this machine):
#   ip route  -> TWO default routes: src .201 (NetworkManager) and src .200 (networkd)
#   networkctl -> State routable, Address .200, Network File 20-wlan.network
#   nmcli      -> wlan0:connected
# Two DHCP clients on one interface: it works by accident and breaks on its own.
#
# It does not touch the association while there is one: first it takes away from
# networkd the right to configure wlan0 (NM already has its own address and route),
# and only then retires iwd, which is configured with [DriverQuirks]
# DefaultInterface=true so it does not destroy the netdev on exit.
#
# Usage: sudo wifi-single-owner.sh [--dry-run] [--yes]
# Exit: 0 single owner verified, 1 refused, 2 aborted and recovered, 3 no network.
set -uo pipefail

readonly NETWORKD_WLAN=/etc/systemd/network/20-wlan.network
readonly NM_CONF=/etc/NetworkManager/conf.d/wifi-backend.conf
readonly DEV=wlan0
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly HERE

DRY_RUN=0
ASSUME_YES=0
for arg in "$@"; do
	case "$arg" in
		--dry-run) DRY_RUN=1 ;;
		--yes | -y) ASSUME_YES=1 ;;
		-h | --help) sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
		*) echo "argumento desconocido: $arg" >&2; exit 1 ;;
	esac
done

say() { printf '\n== %s\n' "$*"; }
info() { printf '   %s\n' "$*"; }
warn() { printf '   ! %s\n' "$*" >&2; }

STAMP=$(date +%Y%m%d-%H%M%S)
STATE_DIR="/var/tmp/wifi-single-owner-$STAMP"

nm_connected() { [ "$(nmcli -t -f DEVICE,STATE device 2>/dev/null | awk -F: -v d="$DEV" '$1==d{print $2}')" = "connected" ]; }
have_ip() { [ -n "$(ip -4 -o addr show dev "$DEV" 2>/dev/null | awk '{print $4}')" ]; }
gateway_up() { local gw; gw=$(ip route show default 2>/dev/null | awk '{print $3}' | head -1); [ -n "$gw" ] && ping -c1 -W2 "$gw" >/dev/null 2>&1; }
default_routes() { ip route show default 2>/dev/null | wc -l; }
networkd_owns_wlan() {
	networkctl status "$DEV" 2>/dev/null | grep -qE "Network File:.*20-wlan.network" &&
		networkctl status "$DEV" 2>/dev/null | grep -qE "^ *Address:"
}
ssid() { nmcli -t -f ACTIVE,SSID device wifi 2>/dev/null | awk -F: '$1=="yes"{print $2; exit}'; }

status_block() {
	info "nmcli:      $(nmcli -t -f DEVICE,STATE,CONNECTION device 2>/dev/null | grep "^$DEV:" || echo 'no device')"
	info "address:    $(ip -4 -o addr show dev "$DEV" 2>/dev/null | awk '{print $4}' | paste -sd' ')"
	info "rutas def:  $(default_routes)"
	info "networkd:   $(networkd_owns_wlan && echo 'owns wlan0 (it should NOT)' || echo 'does not own wlan0 (correct)')"
	info "iwd:        $(systemctl is-active iwd 2>&1)/$(systemctl is-enabled iwd 2>&1)"
}

wait_owner() {
	local tries="${1:-15}" i
	for i in $(seq 1 "$tries"); do
		sleep 2
		if nm_connected && gateway_up; then
			return 0
		fi
		info "t+$((i * 2))s nmcli=$(nm_connected && echo connected || echo no) ip=$(have_ip && echo yes || echo no) gw=$(gateway_up && echo ok || echo no)"
	done
	return 1
}

recover() {
	say "RECOVERY — restoring the network with the panic button"
	if [ -x "$HERE/wifi-rescue.sh" ]; then
		"$HERE/wifi-rescue.sh"
		return $?
	fi
	warn "wifi-rescue.sh not found; by hand: sudo iwctl station $DEV connect '$(ssid)'"
	return 1
}

if [ "$DRY_RUN" = "1" ]; then
	say "dry run — nothing will be changed"
	info "backend NM: $(grep -E '^wifi\.backend=' "$NM_CONF" 2>/dev/null | cut -d= -f2 || echo '?')"
	info "quirk iwd:  $(grep -q DefaultInterface /etc/iwd/main.conf 2>/dev/null && echo 'yes' || echo 'NO (required)')"
	say "ahora"; status_block
	info "plan: move 20-wlan.network -> verify NM holds the connection"
	info "      -> disable --now iwd -> verify the single owner"
	exit 0
fi

[ "$(id -u)" = "0" ] || { echo "run: sudo $0" >&2; exit 1; }

if [ "$(grep -E '^wifi\.backend=' "$NM_CONF" 2>/dev/null | cut -d= -f2)" != "wpa_supplicant" ]; then
	warn "NetworkManager backend is not wpa_supplicant; run wifi-rescue.sh first"
	exit 1
fi
if ! nm_connected; then
	warn "NetworkManager is not connected; this script assumes NM holds the link"
	warn "run first: sudo wifi-rescue.sh"
	exit 1
fi
if ! grep -q DefaultInterface /etc/iwd/main.conf 2>/dev/null; then
	warn "falta [DriverQuirks] DefaultInterface=true en /etc/iwd/main.conf"
	warn "without it, stopping iwd can destroy the interface. Run: sudo wifi-drop-iwd.sh"
	exit 1
fi

if [ "$ASSUME_YES" != "1" ]; then
	printf 'This leaves NetworkManager as the only owner of wlan0 and retires iwd.\nEvery step is verified; if something drops, run the panic button. Continue? [y/N] '
	read -r answer
	[[ "$answer" == [yY]* ]] || { echo "aborted"; exit 1; }
fi

say "starting state"; status_block
mkdir -p "$STATE_DIR"
[ -f "$NETWORKD_WLAN" ] && cp -a "$NETWORKD_WLAN" "$STATE_DIR/20-wlan.network.bak"
for u in NetworkManager wpa_supplicant iwd systemd-networkd; do
	printf '%s %s/%s\n' "$u" "$(systemctl is-active "$u" 2>&1)" "$(systemctl is-enabled "$u" 2>&1)"
done >"$STATE_DIR/units.txt"
info "backup en $STATE_DIR"

say "1/3 networkd stops configuring wlan0 (NM already has its address)"
if [ -f "$NETWORKD_WLAN" ]; then
	mv -f "$NETWORKD_WLAN" "$STATE_DIR/20-wlan.network.moved"
	info "movido $NETWORKD_WLAN"
else
	info "it was not there"
fi
systemctl restart systemd-networkd
sleep 2
status_block

say "2/3 verifying that NetworkManager holds the connection"
if ! wait_owner 15; then
	warn "NM lost the connection when networkd let go"
	TARGET=$(ssid)
	if [ -n "$TARGET" ]; then
		info "bringing profile '$TARGET' up with NM"
		nmcli connection up "$TARGET" >/dev/null 2>&1
	fi
	if ! wait_owner 15; then
		warn "NM could not hold it"
		# give networkd its file back before recovering
		[ -f "$STATE_DIR/20-wlan.network.moved" ] && mv -f "$STATE_DIR/20-wlan.network.moved" "$NETWORKD_WLAN"
		systemctl restart systemd-networkd
		recover || exit 3
		exit 2
	fi
fi
info "NM connected with its own route"

say "3/3 retiring iwd (no longer owns the netdev: quirk applied)"
systemctl disable --now iwd 2>/dev/null
info "iwd: $(systemctl is-active iwd 2>&1)/$(systemctl is-enabled iwd 2>&1)"
sleep 2

# Measured on this machine: stopping iwd ALWAYS drops the association, even with
# the quirk and even when iwd is not the connected supplicant -- the quirk saves
# the netdev, not the 802.11 session. Bring the profile back immediately; do not
# wait twenty seconds watching it not come back.
if ! wait_owner 3; then
	TARGET=$(ssid)
	if [ -n "$TARGET" ]; then
		info "stopping iwd cut the link (expected); bringing '$TARGET' back up with NM"
		nmcli connection up "$TARGET" >/dev/null 2>&1
	fi
	if ! wait_owner 15; then
		warn "it did not come back after reactivating the profile"
		recover || exit 3
		exit 2
	fi
fi

say "final verification"
status_block
if nm_connected && gateway_up && ! networkd_owns_wlan && [ "$(default_routes)" -le 1 ]; then
	printf '\n   ✔ SINGLE OWNER: NetworkManager (%s, %s), no networkd or iwd in between\n\n' \
		"$(ip -4 -o addr show dev "$DEV" | awk '{print $4}')" "$(ssid)"
	info "backup: $STATE_DIR"
	exit 0
fi
warn "final state is not the expected one; read the block above"
exit 2
