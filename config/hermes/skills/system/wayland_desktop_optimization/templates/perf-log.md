# Performance log

- Date: <YYYY-MM-DD>  - Uptime/load at test: <...>
- Budget: <idle CPU %, RSS, start time, latency>

| Step | Change | Baseline | After | Verdict |
| --- | --- | --- | --- | --- |
| 0 | baseline only | <numbers> | - | - |
| 1 | <option or unit changed> | <same workload> | <numbers> | kept / reverted |

## Evidence

- Commands: `<exact command>`
- Journal check: `journalctl --user -b -p err --since ...` — <clean or lines>
- Visual/session check: <reload OK, no glitches>
- Rollback command if needed: <hyprctl reload / config file backup>
