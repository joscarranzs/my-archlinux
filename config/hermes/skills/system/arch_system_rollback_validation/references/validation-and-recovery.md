# Validation and recovery recipes (this machine)

## Backup primitives

```bash
cp -a file file.bak-$(date +%F-%H%M)             # single config file
tar -czf ~/.backups/etc-$(date +%F).tar.gz -C / etc/<paths>   # several files (tar exists; rsync does not)
git -C ~/.dotfiles status --short                # clean check before edits
git -C ~/.dotfiles restore config/hypr/hyprland.lua   # restore tracked dotfile
pacman -Qqe > ~/.backups/pkglist-$(date +%F).txt # installed explicit packages
```

- Dotfile symlinks: `~/.config/hypr` → `~/.dotfiles/config/hypr`, same for `quickshell`, `kitty`, ...; edit and restore the target, not the symlink directory.
- Backups belong outside `~/.config` and outside the changed tree.
- No snapshots here: `lsblk -f /` → ext4 on `/dev/mapper/root`; no `btrfs`, `snapper`, `timeshift`, `lvs`/`lvcreate` installed. If a future setup has btrfs or LVM tools, snapshot before risky changes and state the mount point.

## Static validation commands

```bash
luac -p ~/.config/hypr/hyprland.lua           # Hyprland 0.57 Lua syntax
hyprland --verify-config -c /path/copy.lua    # also RUNS top-level hl.exec_cmd: strip side effects
bash -n script.sh
python3 -m py_compile script.py
systemd-analyze --user verify ~/.config/systemd/user/foo.service
systemd-analyze --user verify foo.service
```

- For Hyprland, copy the config module set to a temp dir, remove/replace `hl.exec_cmd` and autoexec, then verify.

## Isolation tools available here

- `dbus-run-session -- <cmd>`: throwaway session bus for a script/unit test.
- `systemd-run --user --wait --collect --unit name <cmd>`: transient unit, gone after exit; check journal via `journalctl --user -u name`.
- `systemd-nspawn`: container for package/config experiments (needs setup; not for session login tests).
- Nested compositor: start `Hyprland -c <copy.lua>` from the live Wayland session for a disposable config (uses the nested backend); stop it when done.
- `timeout 10 qs -p <dir>` for QML probes, then `pgrep -af qs` and `pkill -f 'qs -p <dir>'`.

## Reading logs after each step

```bash
journalctl -b -p err --since "2 min ago"          # system journal, current boot
journalctl --user -b -p err --since "2 min ago"   # user units
journalctl -b -1 -p err                            # previous boot (persistent: /var/log/journal exists)
journalctl --user -u <unit> -b --no-pager | tail -30
journalctl --user -b -g 'pattern'                  # keyword search in messages
systemctl --failed; systemctl --user --failed
hyprctl configerrors
```

## Rollback paths

| What | Rollback |
| --- | --- |
| Hyprland config file | restore `.bak-*` or `git restore`; save auto-reloads or `hyprctl reload` |
| Hyprland runtime value | `hyprctl reload` reverts `hyprctl eval` changes |
| Quickshell QML | revert file, restart the config (`qs ipc` toggle or restart the instance) |
| User unit | `systemctl --user disable --now <unit>`, restore unit file, `daemon-reload` |
| Package | `sudo pacman -U /var/cache/pacman/pkg/<pkg>-<oldver>.pkg.tar.zst` (cache is 1.1 GB; `-Scc` deletes it) |
| Theme files | revert JSON in `~/.dotfiles/theme/` and re-run `scripts/theme/apply.py` |

## When the desktop is broken

- Hyprland emergency binds registered when no bind exists: `SUPER+Q` terminal, `SUPER+R` hyprlauncher, `SUPER+M` exit.
- Switch to a TTY with Ctrl+Alt+F3 (or another free VT), log in, restore the file, then return and `hyprctl reload`.
- If the compositor is gone: log in on the TTY and `start-hyprland` (or fix config first); keep a rescue path (Arch install media) ready for login-critical edits — ArchWiki System maintenance recommends it.
- Never debug a broken session from inside an untested reload when a backup is one command away: restore first, diagnose after.
