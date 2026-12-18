# pacman, paru and pacnew recipes

## Query before acting

```bash
pacman -Si <pkg>            # repo candidate: version, depends, conflicts, replaces, optdepends
pacman -Qi <pkg>            # installed: version, required by, backup[] paths
pacman -Qii <pkg>           # also lists backup files and their md5 state
pacman -Ql <pkg>            # files owned by a package
pacman -Qo /path/file       # owner of a file
pacman -Qkk <pkg>           # verify installed file checksums
pacman -Dk                  # check local database consistency
pacman -Qu                  # upgrades available (db as last synced)
checkupdates                # pending updates with fresh sync in a temp db
pacman -Qdtq                # orphaned dependencies
pacman -Qm                  # foreign / AUR packages
```

## Full upgrade rules (ArchWiki: System maintenance)

- Supported: `sudo pacman -Syu`. Unsupported: `pacman -Sy pkg`, `pacman -Sy` then `pacman -S pkg`, `-Syuw`, partial upgrades via `IgnorePkg`/`IgnoreGroup`.
- If a sync succeeds and the upgrade fails, resolve the `-Su` part before any other operation.
- Read https://archlinux.org/ before upgrades touching kernel, systemd, glibc, wayland or the graphics stack.
- Reboot/restart after library/kernel upgrades; already-running processes keep old mappings.
- `--overwrite`, `-Rdd`, `-d`, `--nodeps`: only with explicit upstream guidance.

## AUR with paru

```bash
paru -S <pkg>          # PKGBUILD review, build, install (never as root)
paru -Sua              # AUR-only sysupgrade
paru -Syu              # repo + AUR upgrade (default action of bare paru)
paru -G <pkg>          # clone PKGBUILD only
paru -Sc               # clean paru build/cache
```

- Foreign packages must be rebuilt when dependencies bump sonames; `paru -Sua` after repo upgrades.
- Check PKGBUILD source, upstream last commit and AUR comments before trusting a package.

## .pacnew / .pacsave (ArchWiki: pacman/Pacnew and Pacsave)

Pacman compares three MD5s (original, current, new). When all three differ it leaves the live file and writes `<file>.pacnew`. A removal of a modified `backup` file leaves `<file>.pacsave` unless `-n` is used.

```bash
pacdiff -o                 # list what is pending
sudo pacdiff -s            # merge interactively (sudoedit)
DIFFPROG=meld sudo pacdiff -s
sudo pacdiff -s --threeway # 3-way merge using cache base
```

Merge loop per file: read `.pacnew`, apply the new upstream change to the live file while keeping local edits, reload the affected daemon (`systemctl daemon-reload`, `sshd -t`, `nginx -t`, ...), then delete the `.pacnew`. Never copy `.pacnew` over the live file without comparing.

## Cache and cleanup

```bash
paccache -rk3              # keep 3 newest versions of installed packages
paccache -ruk0             # remove all cached uninstalled packages (careful)
paru -Sc                   # paru's own cache
sudo pacman -Sc            # pacman cache, keep installed versions (prompts)
```

- Downgrade from cache: `sudo pacman -U /var/cache/pacman/pkg/<pkg>-<oldver>.pkg.tar.zst`.
- Orphans: `pacman -Qdtq` then `sudo pacman -Rns <list>`; optional dependencies are not orphans, review first. `paru -c` removes "unneeded" deps, review its list.

## Post-change checks

```bash
systemctl --failed
systemctl --user --failed
journalctl -b -p err --since "10 min ago"
pacdiff -o
```
