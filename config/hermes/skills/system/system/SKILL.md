---
name: system
description: Use when fixing or changing this Arch/Hyprland machine.
version: 1.0.0
author: joscarranzs
license: MIT
platforms: [linux]
prerequisites:
  commands: [git, hyprctl, systemctl, nmcli]
metadata:
  hermes:
    tags: [system, arch, hyprland, quickshell, dotfiles, repair, linux]
    related_skills: [design-concepts]
    category: system
    requires_toolsets: [terminal, files]
---

# System

This machine is an Arch Linux desktop: Hyprland 0.57.2 configured in **Lua**, a Quickshell
shell written in-house, SDDM on Wayland, PipeWire audio, NetworkManager on `wlan0`, and
Hermes running as a systemd user gateway. Everything that defines it lives in
`~/.dotfiles` (GitHub `joscarranzs/my-archlinux`, branch `development`) and reaches `$HOME`
through symlinks.

Read this before touching anything. Loading it costs ~2k tokens; re-discovering the layout
costs ten shell calls and a wrong assumption.

## Ground rules

1. **`~/.dotfiles` is the source of truth.** Editing through a symlink edits the repo —
   good — but `git -C ~/.dotfiles status` must be clean-ish before you start, or you will
   not know which changes are yours.
2. **Never edit a generated file.** `theme/*.json` → `scripts/theme/apply-theme.py` →
   `config/hypr/{look,theme,animations,looknfeel}.lua` and Quickshell token files. Change
   the JSON or the token recipe, then re-run the generator.
3. **A new `*.lua` in `~/.config/hypr` does nothing until it is loaded.**
   `hyprland.lua` calls `dofile` on each satellite through a local `load()` helper; add the
   name there or the file is dead weight.
4. **Verify with the subsystem's own tool**, not with what the file says:
   `hyprctl` for the compositor, `systemctl`/`journalctl` for units, `nmcli` for network,
   `wpctl`/`pactl` for audio, `quickshell` logs for the shell, `hermes plugins list` for
   plugins. A config file that parses is not a system that works.
5. **Reload, do not reboot.** `hyprctl reload` for Hyprland, `systemctl --user restart
   hermes-gateway` (or the plugin reload path) for Hermes, restart the Quickshell process
   for shell changes, `nmcli connection up` for network. Reboot only for kernel, SDDM,
   systemd unit files under `/etc`, or LUKS/boot changes.
6. **Fail open.** A broken panel, lock script or plugin must degrade, not brick the
   session. Anything touching the lock or suspend path must keep a way back in.
7. **Never delete state you did not create.** Backups, git tags, gateway DBs and
   `~/.hermes` history are recovery scaffolding. Remove code, not history.

## The stack, layer by layer

| Layer | What runs | Where it is defined |
|---|---|---|
| Boot | systemd, LUKS root, ext4 | kernel cmdline, `/etc/`, `etc/systemd/` in the repo |
| Display manager | SDDM (Wayland) | `/etc/sddm.conf.d/{10-wayland,30-theme}.conf`, `config/sddm/` |
| Compositor | Hyprland 0.57.2, scrolling layout | `config/hypr/hyprland.lua` + satellites |
| Shell | Quickshell panels (13 folders) | `config/quickshell/<panel>/shell.qml` |
| Session glue | bash scripts | `scripts/session/*.sh`, reachable as `~/.scripts/` |
| Theme | JSON → generator → Lua + QML tokens | `theme/*.json`, `scripts/theme/apply-theme.py` |
| Network | NetworkManager (+docker bridges) | NM profiles, `docs/wifi-iwd-to-networkmanager.md` |
| Audio | PipeWire + WirePlumber (user units) | defaults, nothing bespoke |
| Power | hypridle + logind fragments + ppd | `config/hypr/hypridle.conf`, `etc/systemd/*` |
| Agent | Hermes gateway (systemd user unit) | `~/.hermes/config.yaml`, `~/.hermes/plugins`, skills |

## Where do I touch X?

| Task | File | Verify |
|---|---|---|
| Keybind, window rule, exec-once | `config/hypr/hyprland.lua` | `hyprctl reload`, then press it |
| Monitors, scale, workspace rules | `config/hypr/monitors.lua` | `hyprctl monitors -j` |
| Colours, gaps, borders, blur | `theme/look.json` + `theme/colors.json`, regenerate | `hyprctl getoption general:border_size` |
| Animations, curves | `theme/animations.json`, regenerate | `hyprctl animations` |
| A panel's behaviour | `config/quickshell/<panel>/` | restart Quickshell, read its stderr |
| Lock screen | `config/quickshell/lockscreen/`, `scripts/session/lockscreen.sh` | `loginctl lock-session` |
| Idle timeout | `config/hypr/hypridle.conf` | `systemctl --user status hypridle` |
| Lid / suspend key | Hyprland bind `switch:on:Lid Switch` → `scripts/session/lock-and-suspend.sh` | close the lid, or run the script |
| Wi-Fi | `nmcli`, profiles under `/etc/NetworkManager` | `nmcli device status` |
| Audio default sink, mute | `wpctl status`, `scripts/session/` helpers | `wpctl get-volume @DEFAULT_AUDIO_SINK@` |
| Hermes model, plugins, skills | `~/.hermes/config.yaml`, `~/.hermes/plugins`, `~/.hermes/skills` | `hermes plugins list`, `hermes skills list` |
| A one-off system task | `scripts/system/*` (clean-system, optimize-system, install-*) | run it, read its output |

## Repair protocol

1. **Reproduce with a command, not with a memory.** Get one line of real output that shows
   the failure (`journalctl --user -u X -n 50`, `hyprctl`, `nmcli`, `wpctl`).
2. **Locate the owner** using the tables above. Say out loud which layer you are changing.
3. **Read the current file** before editing. The repo carries comments that record why a
   value is what it is; deleting the comment usually means re-learning the bug.
4. **Change one layer, reload that layer, verify.** Do not edit three files and reload once.
5. **Record what you changed** in the commit message in English, conventional commits, and
   mention the verification you actually ran.

## Verify the whole thing is alive

```bash
hyprctl version | head -1                 # compositor responds
hyprctl monitors -j | jq -r '.[].name'    # screens, and the shell sees them
systemctl --failed --no-legend            # system units
systemctl --user is-active hermes-gateway hypridle
nmcli device status | head -5
wpctl status | head -12
git -C ~/.dotfiles status --short | head
```

## References

- `references/boot-and-session.md` — kernel, LUKS, systemd units, SDDM, logind/sleep, power.
- `references/desktop.md` — Hyprland Lua internals, binds, Quickshell panels, lock/idle chain, theme pipeline.
- `references/dotfiles.md` — repo layout, branch workflow, symlink map, scripts inventory, wrapper traps.
- `references/hermes.md` — gateway service, config keys, plugins, skills, cron, reload paths.
- `references/repairs.md` — symptom → cause → fix → verify playbook for the common breakages.
