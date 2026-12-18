# Change and rollback record

- Date: <YYYY-MM-DD>
- Change: <one sentence> — files/units/packages: <list>
- Blast radius: <session / login / package set / user services>
- Filesystem check: <`lsblk -f /` result; snapshots available? none on ext4 without tooling>
- Backup: <path of .bak / tarball / git commit reference>
- Static validation: `<command>` → <exit 0 / output>
- Isolated test: <where and result, if any>
- Applied steps and journal checks:
  1. <step> — `hyprctl configerrors` / `journalctl -b -p err` → <clean or lines>
- Rollback command ready: `<exact command>`
- Rollback proven: <yes, executed on <date> / not exercised, reason>
- Residual risk: <...>
