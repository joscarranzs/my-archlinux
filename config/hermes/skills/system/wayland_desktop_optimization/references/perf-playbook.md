# Performance playbook (Hyprland 0.57 + Quickshell 0.3.2, Intel UHD iGPU)

## Commands verified on this box

```bash
systemd-analyze --user blame             # user units start times
systemd-analyze --user critical-chain
systemctl --user list-units --type=service --state=running
systemctl --user --failed
ps -eo pid,comm,%cpu,%mem --sort=-cpu | head -15
free -h
hyprctl version
hyprctl systeminfo
hyprctl getoption <category:option>
hyprctl eval 'hl.config({ ["misc.vrr"] = 0 })'
journalctl --user -b -p err --since "10 min ago"
```

Not installed here (check before assuming): `powertop`, `btop`, `nvtop`, `perf`, `valgrind`. Ask before installing.

## Hyprland options worth measuring

| Option | Type | Effect |
| --- | --- | --- |
| `animations:enabled` | bool | master switch for all animations |
| `decoration:shadow:enabled` | bool | per-window shadow rendering |
| `misc:vrr` | int | 0 off, 1 on, 2 fullscreen-only (FAQ recommendation for limited hardware) |
| `render:direct_scanout` | int | 1 avoids an extra copy for fullscreen clients |
| `general:allow_tearing` | bool | tearing only with a matching window rule |
| `decoration:blur:enabled` | bool | check existence first with `getoption` |

- Names change across versions: `misc:vfr` returned "no such option" on 0.57.2. Always `hyprctl getoption <cat:opt>` first.
- Temporary changes: `hyprctl eval 'hl.config({...})'` vanish on reload. Permanent: edit `hyprland.lua`/theme JSON via `hyprland_config_engineering`.
- Animations, curves and speeds live in generated `animations.lua` from `theme/motion.json`; edit JSON and run `scripts/theme/apply.py`.

## Quickshell and session helpers

- Quickshell FAQ: one process for the whole shell; per-widget processes use significantly more memory. Hidden panels go through `Loader`/`LazyLoader`.
- Polling scripts: check the top `%cpu` processes; state helpers that poll every second show up even when idle. Prefer event sources (Hyprland events, PipeWire signals, `Process` with `SplitParser` streams).
- Inspect processes: `ps -eo pid,ppid,rss,pcpu,comm,args --sort=-rss | head -20`; Quickshell RSS with `ps -o pid,rss,comm -C quickshell`.
- Local session helpers run as transient user units (`hc-*` from `systemd-run`); inspect with `systemctl --user list-units --all 'hc-*'` and `systemctl --user status <unit>` rather than killing them.

## User unit tuning

- Startup cost: `systemd-analyze --user blame`, `critical-chain`. Disable unused: `systemctl --user disable --now <unit>`.
- Environment for user units: `~/.config/environment.d/*.conf` + `systemctl --user daemon-reload`; verify with `systemctl --user show-environment`.
- Failed units: `systemctl --user --failed`; logs: `journalctl --user -u <unit> -b`.
- Timeout on shutdown: drop-ins in `~/.config/systemd/user/<unit>.d/` with `TimeoutStopSec=`.

## Measurement hygiene

- Same workload, same machine load; run each measurement at least 3 times, compare medians/inspread.
- Change one variable; record baseline before touching anything.
- GPU measured indirectly via CPU/GPU utilization in `ps`/`journal`; no discrete GPU on this machine, so cross-check compositor options, not nvidia tools.
- Keep accepted changes in git-tracked config (dotfiles) and rerun the theme gates if tokens change.
