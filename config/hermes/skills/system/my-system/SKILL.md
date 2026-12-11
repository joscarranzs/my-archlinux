---
name: my-system
description: Use when changing this Arch/Hyprland box or its dotfiles.
version: 1.0.0
author: hermes
license: MIT
platforms: [linux]
prerequisites:
  commands: [git, hyprctl, quickshell, systemctl, nmcli]
metadata:
  hermes:
    tags: [system, arch, hyprland, quickshell, dotfiles, hardware, linux]
    category: system
    requires_toolsets: [terminal, file]
---

# My system

Live profile of this machine, read off the running system on 2026-12-09. Load this instead of
re-deriving the box with `lscpu`/`ls ~/.config`/`cat README` on every session. When a fact here
contradicts the machine, the machine wins — fix this file.

## The box

| | |
|---|---|
| Host | `msi` — MSI Modern 14 B10MW laptop, BIOS `E14D1IMS.10B` (2020) |
| CPU / GPU | Intel i3-10110U, 2C/4T · Intel UHD CometLake-U (iGPU only, no dGPU) |
| RAM / disk | 7.6 GiB (~2.7 used, 4.9 buff/cache) · 116 GB LUKS+LVM root `/dev/mapper/root`, 27% used |
| OS | Arch Linux rolling, kernel `7.3.7-arch1-1`, x86-64 |
| Boot | limine (grub + efibootmgr also installed) · zram-generator · ufw |
| Session | **Hyprland 0.57.2 on Wayland** (`wayland-1`), SDDM greeter, PipeWire |
| Shell | **bash**, not zsh. `~/.bash_profile` sources `~/.bashrc` |

Consequences worth remembering: an iGPU with 2.6 GB shared memory means Quickshell effects and
`decoration.shadow` are off on purpose — do not "restore" them. Hibernation is disabled
system-wide and there is no swap file for it.

## Source of truth

Everything that defines the desktop is in **`~/.dotfiles`** → GitHub `joscarranzs/my-archlinux`,
branch `development`, last checked clean and level with `origin/development`. `$HOME` reaches it
through symlinks:

```
~/.dotfiles/config/*   -> ~/.config/*        (except hermes/ and systemd/, see below)
~/.dotfiles/scripts    -> ~/.scripts
~/.dotfiles/theme      -> ~/.theme
~/.dotfiles/wallpapers -> ~/.wallpapers
```

Untracked on purpose: `~/.hermes/config.yaml` (agent rewrites it), `~/.config/nvim` (own repo
`joscarranzs/neovim-config`), catalog-installed plugins (provenance in
`~/.hermes/plugins/.install-metadata.json`).

Read `~/.dotfiles/README.md` before touching a surface — it is a per-panel spec (why brightness
goes through logind, why the battery reads upower, why wifi has no "forget"). `AGENTS.md` there
holds the budget and delegation rules. `docs/` holds `design-system.md`, `maintenance.md`, and
`wifi-iwd-to-networkmanager.md`.

## Ground rules

1. **Edit the repo, not the symlink target's copy.** There is only one file; edit it via
   `~/.dotfiles/config/...` and commit there. Check `git -C ~/.dotfiles status` first so you can
   tell your changes from pre-existing ones.
2. **Never hand-edit a generated file — fix the template.** `theme/*.json` →
   `~/.dotfiles/scripts/theme/apply-theme.py` → `config/kitty/theme.conf`, `~/.config/starship.toml`,
   `config/hypr/{theme,look,animations}.lua`, Quickshell `Appearance.qml`, SDDM artwork. Templates
   live in `scripts/theme/templates/{general,tools}/`. A correction applied to the generated file is
   deleted by the next run and can take a whole surface down: a hand-added label-metrics block in the
   launcher's `Appearance.qml` disappeared on regeneration and the launcher stopped rendering because
   its grid still bound to those properties. Verify drift without writing:
   `./scripts/theme/apply-theme.py --check`, then smoke-test the surfaces you regenerated
   (`quickshell -p ~/.config/quickshell/<panel>/test.qml` — a clean start prints
   `Configuration Loaded` and no QML errors).
3. **A new `~/.config/hypr/*.lua` is dead until loaded.** `hyprland.lua` pulls satellites
   through a local `load()` helper; add the name there.
4. **Verify with the subsystem's own tool**, not the file's text: `hyprctl configerrors`,
   `systemctl --user status`, `nmcli`, `hermes skills list`.
5. **Re-derive a mutable fact before quoting it.** This file and `references/*.md` hold state that
   moves: installed plugins, branches, worktrees, package lists. Quote one only after the command
   behind it agrees (`hermes plugins list`, `git worktree list`, `hermes skills list`); reading a
   reference as current is how a plugin deleted months ago gets described as installed.

## Reloading

```bash
hyprctl reload && hyprctl configerrors      # Hyprland (live session)
quickshell -p ~/.config/quickshell/<panel>/test.qml   # preview a panel, no layer-shell
~/.scripts/session/<panel>.sh               # live panel (also a toggle)
./scripts/theme/apply-theme.py              # after editing theme/*.json
```

Never `systemctl restart systemd-logind` on a live graphical session — it kills the session.
logind drop-ins only take effect on reboot.

## Hard-won gotchas

- **The laptop lid is physically broken** (2026-12) and permanently open: `switch:on:Lid Switch`
  never fires, so lock-and-suspend from the lid is unreachable. Leave the bind in place; shut down
  manually. A mini PC + external monitor is planned, which retires that whole flow.
- **logind does not act on lid/suspend/idle** (`etc/systemd/logind.conf.d/00-suspend.conf` sets them
  `ignore`) — Hyprland owns the lid, `hypridle` only locks (9 min on battery, 24 min on AC).
- **Brightness writes through logind** `SetBrightness` on `/session/auto`; sysfs is `root:root 0644`
  and `brightnessctl`/`light` are not installed.
- **Battery reads upower, not sysfs**: `BAT1` publishes no `power_now` / `design_capacity`, so drain
  rate and health only exist over D-Bus.
- **NetworkManager is the only owner of `wlan0`** (`wifi.backend=wpa_supplicant`); iwd is retired and
  `disabled`, kept only as the emergency fallback stack.
- **Hyprland config is Lua**, so `hyprctl keyword monitor …` answers "unknown request" — use
  `hyprctl eval 'hl.monitor({...})'`.
- **`~/.hermes/skills` is a real directory, not the documented symlink**, and the `skills` worktree
  exists at `~/.local/share/hermes/skills` on branch `skills` of the same repo. The two copies
  drift: a skill edit must be written to both (`~/.hermes/skills/<cat>/<name>/` and
  `~/.local/share/hermes/skills/config/hermes/skills/<cat>/<name>/`), and the worktree copy is the
  one that gets committed and pushed. **`rsync` is not installed**: bulk-sync with Python
  `shutil.copytree(..., dirs_exist_ok=True)` per skill directory, skipping the live-only
  housekeeping (`.hub`, `.locks`, `.bundled_manifest`, `.curator_*`, `.usage.json*`), then
  `git add -A config/hermes/skills` in the worktree. Bundled skills were deleted with
  `hermes skills opt-out --remove`, so `hermes skills list` shows local skills plus `hermes-agent`.
  Details in `references/hermes.md`.

## Deeper

- `references/keybinds.md` — every bind and what it opens.
- `references/surfaces.md` — Quickshell panels, scripts, session/boot chain.
- `references/toolchain.md` — languages, editors, package lists, maintenance commands.
- `references/hermes.md` — model/provider, plugins, skills branch, session-context, spend.
