# Audit playbook: commands and how to read them

Per-area commands for this Arch + Hyprland 0.57 + Quickshell 0.3.2 box. Run read-only first; fixes belong to the owning skill.

## systemd units

```bash
systemctl --failed --no-legend --no-pager
systemctl --user --failed --no-legend --no-pager
systemctl --user list-units --state=running | head -30
systemd-analyze blame | head -10
```

Empty `--failed` on both buses is the baseline. A failed user unit after login usually means a missing binary, a bad unit path or an XDG variable; read `systemctl --user status <unit>` and `journalctl --user -u <unit> -b`.

## journalctl

```bash
journalctl -b -p 3 --no-pager -o cat -n 60        # system, this boot, errors only
journalctl --user -b -p 3 --no-pager -o cat -n 60  # session bus
journalctl -b -p 4 --no-pager -o cat -n 60         # include warnings
journalctl --user -b -u <unit> --no-pager
```

- `-p 3` = emerg(0)..err(3); `-p 4` adds warnings. Use `-o cat` to drop timestamps and unit prefixes so duplicates collapse.
- `-b` is the current boot; `--since "1 hour ago"` for a window; `-k` for kernel messages (GPU, firmware, wifi).
- Known benign noise on this box: dbus-broker duplicate portal service name and repeated "Failed to start Portal service (GTK/GNOME implementation)"; check whether a portal backend is actually missing before ignoring.
- A single pipewire `connection_data ... error -5` right after logout is a client disconnect, not a crash.
- ACPI `AE_NOT_FOUND` / `No handler for Region` errors from the kernel on this MSI laptop are firmware-level noise unless a device actually fails; note them, don't chase them first.

## pacman state

```bash
find /etc -name '*.pacnew' -o -name '*.pacsave' 2>/dev/null
pacdiff --dry-run 2>/dev/null || pacdiff        # merge with DIFFPROG, never rm blindly
pacman -Qdtq                                     # orphans
pacman -Qm                                      # foreign (AUR/untracked)
checkupdates                                     # pending repo updates
pacman -Qkk <package>                            # file integrity of one package
```

- `.pacnew` means the package shipped a new config and the local one differs; merge the intent, keep local customisations.
- `pacman -Qdtq` lists orphans; verify none is a foreign package dependency before `-Rns`.
- `checkupdates` exits non-zero when there is nothing pending; a reboot may be needed after kernel/systemd updates.

## Dotfiles and syntax

```bash
for e in ~/.dotfiles/config/*; do n=$(basename "$e"); [ -L "$HOME/.config/$n" ] && readlink -f "$HOME/.config/$n" || echo "no symlink: $n"; done
luac -p ~/.dotfiles/config/hypr/*.lua
for f in ~/.dotfiles/scripts/**/*.sh; do bash -n "$f"; done
python3 -m json.tool ~/.dotfiles/theme/*.json >/dev/null && echo theme-json-ok
hyprland --verify-config -c /tmp/hypr-test.lua   # only on a copy stripped of hl.exec_cmd
```

- `~/.config/<name>` must be a symlink to `~/.dotfiles/config/<name>`; a copied directory is drift.
- Special mappings from the README: `config/hermes` is not linked into `~/.config` (only `SOUL.md` to `~/.hermes/SOUL.md`); `config/systemd` links only the `xdg-desktop-portal.service.d` drop-in into `~/.config/systemd/user/`; `config/shell` maps to `~/.bashrc` and `~/.bash_profile`; `herdr-app` is a merged directory whose `settings.json` is symlinked while the app owns the rest.
- `hyprland --verify-config` evaluates the Lua file and runs top-level `hl.exec_cmd`; strip execs into a copy first (observed on 0.57.2).
- `qmllint`/`qmllint6` are not installed here; optional install via `qt6-declarative`.

## Hyprland runtime

```bash
hyprctl configerrors
hyprctl binds -j | python3 -m json.tool | head -40
hyprctl monitors -j
hyprctl layers -j
hyprctl clients -j
ls -t "$XDG_RUNTIME_DIR"/hypr/*/hyprland.log | head -1
```

- `configerrors` must be empty; runtime type errors only show here, not as a crash.
- Binds: 36 on this box; `arg` of `exec_cmd` binds may name a script; a missing script path is a dead shortcut.
- Newest `hyprland.log` in the runtime dir is the live log; ignore `DEBUG from aquamarine` lines (libinput noise) and filter for `error|failed|fatal`.

## Quickshell / QML

```bash
qs list --all                     # one block per running instance: PID, Config path, launch time
qs log -t 40                      # latest Quickshell log lines
qs ipc -c <name> show             # IPC targets of an instance
```

- One instance per config path; two blocks with the same `Config path` are the double-bar bug (kill the stale one, see the earlier cleanup).
- Warnings to chase in `qs log`: `TypeError`, `ReferenceError`, `Binding loop`, `Unable to assign`, `is not a type`, zero-size item.
- Quickshell configs live in `~/.dotfiles/config/quickshell/<name>/shell.qml` via the symlink; each named config needs its `shell.qml`.
- Panel geometry and visual checks belong to `desktop_visual_and_ui_audit`.
