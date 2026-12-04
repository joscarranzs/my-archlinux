# Repairs: symptom → cause → fix → verify

Each entry assumes you ran the verification of the previous step and it failed. Never skip
straight to the fix; the evidence line is what tells you which layer owns the bug.

## A panel does not appear, or appears blank

1. Evidence: launch it by hand — `quickshell -p ~/.config/quickshell/<panel>` — and read
   stderr. QML errors name the file and the line.
2. Cause ladder: missing token (`theme/*.json` never regenerated) → service singleton
   returned null (PipeWire/Hypr IPC not ready) → the launch script exits early
   (`bash -x ~/.scripts/session/<panel>.sh`).
3. Fix in the panel folder, or regenerate the theme. Do not paste a hex literal as a
   workaround — that is how panels drift apart.
4. Verify: panel renders, no stderr, and the bar still draws its own state.

## The bar renders but the values are wrong

- Audio or battery: check the singleton's source first, not the QML.
  `wpctl status`, `cat /sys/class/power_supply/BAT*/capacity`.
- Workspaces: `hyprctl activeworkspace -j`; if the shell disagrees, the event stream
  (`~/.scripts/session/hypr-event-stream.py`) is not connected.
- A number showing `NaN` usually means a PipeWire node without a settled channel map. Guards
  belong in the service singleton, not in every label.

## Lid close does nothing

1. `grep -n "Lid Switch" ~/.config/hypr/hyprland.lua` — the bind must exist.
2. `hyprctl binds | grep -i lid` — Hyprland must have it loaded (reload after editing).
3. Run `~/.scripts/session/lock-and-suspend.sh` by hand; if it suspends, the bind is the
   problem, not power management.
4. Check logind fragments are installed: `grep HandleLidSwitch /etc/systemd/logind.conf.d/*.conf`.
   They must say `ignore`; otherwise logind races the bind.
5. Verify: `journalctl -b -u systemd-logind -n 20` plus one real lid close.

## Idle never locks, or locks too early

- `systemctl --user status hypridle -n 20`: is it running, and did it accept the config.
- `hypridle --config ~/.config/hypr/hypridle.conf` in the foreground prints parse errors.
- Timeouts live in `hypridle.conf` (540 s on battery via `on-battery.sh`, 1440 s on AC).
- Verify without waiting: `loginctl lock-session`.

## Lock screen will not unlock

This is the fail-closed path; treat it as an outage.

1. Switch to another TTY (`Ctrl+Alt+F2`) and log in there.
2. Evidence: `journalctl --user -u hypridle -n 50`, `journalctl -b -u systemd-logind -n 50`,
   and the Quickshell lockscreen stderr.
3. PAM errors (`pam_unix`, `password.conf`) mean the auth stack, not the QML.
4. Never test a PAM change without a second logged-in TTY.
5. Verify: lock and unlock once, then lock and suspend once.

## Wi-Fi does not come back after suspend

1. `nmcli device status` — `wlan0` must be `connected`, not `unavailable`.
2. `systemctl is-active NetworkManager wpa_supplicant` — iwd must be **inactive**; it is
   retired here because it destroyed the netdev on exit
   (`docs/wifi-iwd-to-networkmanager.md`).
3. `nmcli connection up <profile>` before touching drivers.
4. Verify: `ping -c1 1.1.1.1` and `nmcli -f GENERAL.STATE device show wlan0`.

## Audio panel shows the wrong icon or a mute that will not toggle

1. `wpctl status` and `wpctl get-volume @DEFAULT_AUDIO_SINK@` — is the sink sane at the
   source.
2. A node with `volume = NaN` or no channel map makes the glyph band match nothing; clamp in
   the service singleton (`isFinite`), not in the view.
3. Verify: mute/unmute from the panel and from `wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle`;
   both must agree.

## `hyprctl reload` prints `<name>.lua failed`

That is the `pcall` in `hyprland.lua` reporting a satellite error without aborting the
reload. Syntax error or a bad `hl.*` call in that file. Fix the file, reload, and confirm the
line is gone. A silent reload does not prove success — check `hyprctl configerrors`.

## A new Lua config file has no effect

It is not in the `load("…")` sequence in `hyprland.lua`. Hyprland does not glob `*.lua`.
Add the name (keep `monitors` first), reload, verify with the option itself
(`hyprctl getoption general:gaps_out`).

## A theme change did not apply

Order matters: edit `theme/*.json` → `python3 ~/.dotfiles/scripts/theme/apply-theme.py` →
`hyprctl reload` → restart the bar. Skipping the generator leaves the old generated Lua and
tokens in place; editing the generated files gets overwritten on the next run.

## A Hermes tool is missing

1. `hermes plugins list` — enabled *and* present on disk.
2. Tools registered by a plugin reload arrive in the **next** session; a slash command
   arrives immediately.
3. Stale names in `plugins.enabled` for plugins that no longer exist are harmless but hide
   the real state; compare with `ls ~/.hermes/plugins`.
4. Verify: `hermes plugins validate <dir>`, then a fresh session.

## `delegate_task` fails immediately

`delegation.backend` names a backend nobody provides. It must be `default` unless the
`advanced-delegation` plugin is installed. `hermes config get delegation.backend` is the
one-line check.

## Boot drops to an emergency shell

Root is LUKS with `cryptdevice=PARTUUID=…:root root=/dev/mapper/root`. A wrong PARTUUID or a
missing initramfs hook is the usual cause. From the emergency shell: check
`ls /dev/mapper`, `cat /proc/cmdline`, and the bootloader entry. Fix from a live USB or a
working entry — do not re-run `mkinitcpio` blind.

## Something is eating the disk

`df -h /`, then `du -xh --max-depth=2 /home | sort -h | tail`, then
`~/.scripts/system/clean-system`. Docker images are usually the first suspect
(`docker system df`); Hermes caches (`~/.hermes/cache/`) are the second.

## Universal pre-flight for any repair

```bash
git -C ~/.dotfiles status --short        # what is already dirty
bash -n <script>.sh                      # shell syntax
python3 -m py_compile <script>.py        # python syntax
hermes plugins validate <plugin-dir>     # plugin syntax + registration
hyprctl configerrors                     # compositor config state
```

If the fix touches more than one layer, do one layer at a time and verify between.
