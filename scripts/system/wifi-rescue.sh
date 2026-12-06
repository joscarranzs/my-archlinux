#!/usr/bin/env bash
# PANIC BUTTON — put the wifi back with one command, without thinking.
#
#   sudo ~/.dotfiles/scripts/system/wifi-rescue.sh
#
# No arguments, no questions. It does not print "online" until the interface has
# an address and the gateway answers.
#
# This machine has exactly one owner for wlan0: NetworkManager with
# wpa_supplicant as its backend (docs/wifi-iwd-to-networkmanager.md). The script
# enforces that state; it never brings iwd or systemd-networkd back, because
# those are the configuration that was removed for a reason.
#
# What it does, in order:
#   - rewrite the backend drop-in to wpa_supplicant
#   - enable+start wpa_supplicant and NetworkManager
#   - rebuild the connection profile from a stored PSK when the profile lost it
#     (the iwd store is read only if it still exists)
#
# If the interface does not come up, it prints the full state and exits 2: at
# that point the machine needs a terminal and hands, not another script.
set -uo pipefail

readonly NM_CONF=/etc/NetworkManager/conf.d/wifi-backend.conf
readonly DEV=wlan0
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly HERE

say() { printf '\n\033[1m== %s\033[0m\n' "$*"; }
info() { printf '   %s\n' "$*"; }
warn() { printf '   ! %s\n' "$*" >&2; }
ok() { printf '\n\033[1m   ✔ %s\033[0m\n\n' "$*"; }
bad() { printf '\n\033[1m   ✘ %s\033[0m\n\n' "$*"; }

have_ip() { [ -n "$(ip -4 -o addr show dev "$DEV" 2>/dev/null | awk '{print $4}')" ]; }
gateway_up() {
	local gw
	gw=$(ip route show default 2>/dev/null | awk '{print $3}' | head -1)
	[ -n "$gw" ] && ping -c1 -W2 "$gw" >/dev/null 2>&1
}
# An address can be a leftover from something else: "online over wpa_supplicant"
# means NetworkManager itself says the interface is connected.
nm_connected() { [ "$(nmcli -t -f DEVICE,STATE device 2>/dev/null | awk -F: -v d="$DEV" '$1==d{print $2}')" = "connected" ]; }

show() {
	info "wlan0: $(ip -br addr show "$DEV" 2>/dev/null | awk '{print $2, $3}')"
	info "route: $(ip route show default 2>/dev/null | head -1)"
	for u in NetworkManager wpa_supplicant iwd systemd-networkd; do
		info "$u: $(systemctl is-active "$u" 2>&1)/$(systemctl is-enabled "$u" 2>&1)"
	done
}

# The SSID we already know: the active one, then any wireless profile, then the
# iwd store if that still exists on this machine.
known_ssid() {
	local s
	s=$(nmcli -t -f ACTIVE,SSID device wifi 2>/dev/null | awk -F: '$1=="yes"{print $2; exit}')
	[ -n "$s" ] && { printf '%s' "$s"; return; }
	s=$(nmcli -t -f NAME,TYPE connection show 2>/dev/null | awk -F: '$2=="802-11-wireless"{print $1; exit}')
	[ -n "$s" ] && { printf '%s' "$s"; return; }
	# iwctl colours its output: without stripping the ANSI escapes, $1 is a
	# colour code and the name never appears.
	command -v iwctl >/dev/null 2>&1 || return 0
	iwctl known-networks list 2>/dev/null | sed 's/\x1b\[[0-9;]*m//g' \
		| awk 'NF && $0 !~ /Known Networks|^ *-+|^ *Name/ {print $1; exit}'
}

psk_for() {
	local ssid="$1" psk
	psk=$(nmcli -s -g 802-11-wireless-security.psk connection show "$ssid" 2>/dev/null)
	[ -n "$psk" ] && { printf '%s' "$psk"; return; }
	[ -r "/var/lib/iwd/$ssid.psk" ] && sed -n 's/^PreSharedKey=//p' "/var/lib/iwd/$ssid.psk" | head -1
}

if [ "$(id -u)" != "0" ]; then
	echo "run: sudo $0" >&2
	exit 1
fi

SSID=$(known_ssid)
say "wifi-rescue — known ssid: '${SSID:-none}'"
show

say "NetworkManager + wpa_supplicant"
mkdir -p "$(dirname "$NM_CONF")"
cat >"$NM_CONF" <<-'CONF'
	[device]
	wifi.backend=wpa_supplicant
CONF
info "backend written: wpa_supplicant"

systemctl enable wpa_supplicant 2>/dev/null
systemctl start wpa_supplicant 2>/dev/null
info "wpa_supplicant: $(systemctl is-active wpa_supplicant 2>&1)"
systemctl enable NetworkManager 2>/dev/null
systemctl restart NetworkManager 2>/dev/null
info "NetworkManager: $(systemctl is-active NetworkManager 2>&1)"

# A profile can be present with no PSK, and a missing profile answers the same
# way: both cases have to be rebuilt here.
PSK_CURRENT=""
if [ -n "$SSID" ]; then
	PSK_CURRENT=$(nmcli -s -g 802-11-wireless-security.psk connection show "$SSID" 2>/dev/null || true)
fi
if [ -n "$SSID" ] && [ -z "$PSK_CURRENT" ]; then
	PSK=$(psk_for "$SSID")
	if [ -n "$PSK" ]; then
		if nmcli -t -f NAME connection show 2>/dev/null | grep -qxF -- "$SSID"; then
			nmcli connection modify "$SSID" wifi-sec.psk "$PSK" 2>/dev/null
			info "password restored on the existing profile"
		else
			nmcli connection add type wifi con-name "$SSID" ifname "$DEV" ssid "$SSID" \
				wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$PSK" connection.autoconnect yes 2>/dev/null
			info "profile recreated with the stored password"
		fi
	fi
fi

info "waiting for the connection (up to 45s)"
for i in $(seq 1 15); do
	sleep 3
	nm_connected && gateway_up && break
	info "t+$((i * 3))s ip=$(have_ip && echo yes || echo no) gw=$(gateway_up && echo ok || echo no)"
done

if nm_connected && gateway_up; then
	ok "ONLINE over wpa_supplicant — $(ip -4 -o addr show dev "$DEV" | awk '{print $4}')"
	show
	exit 0
fi

bad "NO NETWORK — NetworkManager did not bring wlan0 up"
show
[ -n "$SSID" ] && info "known network: $SSID"
info "by hand, in this order:"
info "  1. nmcli device wifi list"
info "  2. nmcli device wifi connect '$SSID' password '<psk>'"
info "  3. journalctl -u NetworkManager -n 50 --no-pager"
info "  4. rfkill list; ip link show $DEV"
exit 2
