# Boot and session

## What this machine boots into

- Arch Linux, kernel `7.3.6-arch1-2`, `systemd`, timezone `America/Panama` (EST, −0500),
  RTC in UTC, NTP active (`systemd-timesyncd` running).
- Root is **LUKS-encrypted** and `ext4`. Kernel command line:

  ```
  cryptdevice=PARTUUID=809453c4-cfbe-4b98-a3ff-9c8ae07b8bba:root root=/dev/mapper/root
  rootfstype=ext4 zswap.enabled=0 rw quiet loglevel=2
  ```

  Consequences: `zswap` is off by design; a bad `cryptdevice` or `root=` in the bootloader
  config means an emergency shell, not a normal failure. Always back up a bootloader edit.
- Display manager: **SDDM on Wayland**, `enabled`; config fragments
  `/etc/sddm.conf.d/10-wayland.conf` and `30-theme.conf`, theme sources in
  `~/.dotfiles/config/sddm/`. Session is `Hyprland` under `WAYLAND_DISPLAY=wayland-1`.
- `systemd-networkd`, `systemd-resolved` and `systemd-timesyncd` are enabled and running,
  but **NetworkManager owns every interface** (`networkctl` reports `wlan0`, `docker0` and
  the docker bridges as `unmanaged`).

## The one failed unit, explained

`systemd-networkd-wait-online.service` fails on every boot with `status=1/FAILURE`. It is
**expected and harmless** here: the unit waits for a networkd-managed link to come online,
and networkd manages none because NM does. Do not "fix" it by enabling networkd on the
interfaces — that would fight NetworkManager. If the noise bothers you, mask the unit:

```bash
sudo systemctl mask systemd-networkd-wait-online.service
```

## Power and suspend ownership

The lid and the suspend key are **not** handled by logind. From
`~/.dotfiles/etc/systemd/logind.conf.d/00-suspend.conf`:

```
SleepOperation=suspend
HandleLidSwitch=ignore
HandleLidSwitchExternalPower=ignore
HandleLidSwitchDocked=ignore
HandleSuspendKey=ignore
HandleHibernateKey=ignore
IdleAction=ignore
```

and `etc/systemd/sleep.conf.d/00-suspend.conf` allows suspend only
(`AllowHibernation=no`, `AllowSuspendThenHibernate=no`, `AllowHybridSleep=no`, `zswap` off).

So closing the lid is a **Hyprland switch bind** (`hyprland.lua`):

```
switch:on:Lid Switch → ~/.scripts/session/lock-and-suspend.sh
```

That script is the owning path: lock → write a marker → `systemctl suspend`. If suspend
stops working, the ladder is: run the script by hand, then check `hypridle` is running,
then check the bind still exists (`hyprctl binds | grep -i lid`).

`hypridle` (v0.1.8) only *locks* on idle; it never sleeps the machine. `power-profiles-daemon`
is active and is the only thing that should change the platform profile.

## Units worth knowing

| Unit | Kind | Meaning |
|---|---|---|
| `sddm` | system, enabled | display manager |
| `systemd-networkd-wait-online` | system, failed | cosmetic, see above |
| `docker` | system, active | local containers; `docker0` + `br-*` bridges appear in `nmcli` |
| `ufw` | system, active | firewall on; `sshd` is inactive (no remote shell) |
| `pipewire`, `pipewire-pulse`, `wireplumber` | user, active | audio stack |
| `hypridle` | user | idle → lock |
| `hermes-gateway` | user, active | the agent gateway (see `hermes.md`) |

## Verification

```bash
cat /proc/cmdline                       # boot parameters actually used
systemctl --failed --no-legend          # should be only networkd-wait-online
systemctl is-enabled sddm
loginctl show-session "$XDG_SESSION_ID" -p Type -p Active
systemctl status hypridle --no-pager -n 5
```

## Rules

1. Kernel, LUKS, `fstab`, bootloader and `/etc` unit files: reboot required, and test the
   change with a reversible step first (backup the file, keep a root shell open).
2. `etc/systemd/*` in the repo is **not** auto-linked into `/etc`; those files are installed
   by hand or by a `scripts/system/install-*.sh` script. Verify with
   `test -f /etc/systemd/logind.conf.d/00-suspend.conf` after a change.
3. `loginctl lock-session` is the safe way to exercise the lock path without closing the lid.
