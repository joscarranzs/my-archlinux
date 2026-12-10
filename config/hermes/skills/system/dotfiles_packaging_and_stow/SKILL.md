---
name: dotfiles_packaging_and_stow
description: Use when packaging dotfiles for a reproducible install.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Dotfiles, Stow, Reproducibility, Install]
    category: system
    requires_toolsets: [terminal, file]
---

# Dotfiles packaging and stow

Turns a working desktop into a repo someone else — or you after a reinstall — can reproduce:
links instead of copies, idempotent install, exact dependencies. On this box the repo uses
plain symlinks plus `~/.dotfiles/scripts/theme/apply-theme.py`; `stow` is installed and is the upgrade
path when the tree needs to be portable.

## When to Use

- "empaqueta los dotfiles", "cómo reinstalo esto", "quiero stow/chezmoi"
- Before publishing the dotfiles repo or handing the machine to someone else.
- The install steps only exist in your head or in a chat log.
- A reinstall revealed that some config was never in the repo.

## Prerequisites

- `git`, `stow` (installed); `chezmoi` is **not** installed — do not script it in.
- A clean map of what is live-only (`dotfile_architecture_auditing`) before moving anything.

## How to Run

```text
/dotfiles-packaging-and-stow make the repo installable on a fresh Arch box
```

## Quick Reference

| Task | Command |
|---|---|
| Link a package | `stow -t ~ -v <package>` (from the stow dir) |
| Simulate | `stow -n -v -t ~ <package>` |
| Remove links | `stow -D -t ~ <package>` |
| Adopt an existing file | move it into the repo first, then stow |
| Audit live vs repo | `python3 scripts/stow_audit.py ~/.dotfiles/config --ignore hermes,shell,systemd` |
| Idempotent install | `./install.sh --dry-run` then `./install.sh` |
| Missing deps | `pacman -Qq $(cat packages.txt) 2>&1 \| rg 'not found'` |

## Procedure

1. **Decide the layout before moving files**: `config/<app>/` mapped to `~/.config/<app>`, or
   stow packages (`stow/<app>/.config/<app>/`). Mixing both in one repo makes every later
   link ambiguous. This repo already uses `config/<app>` plus explicit `ln -s` in scripts.
2. **Make the install idempotent**: every step must be safe to run twice — `ln -sfn` only after
   removing the old path, `mkdir -p`, `stow --restow`. A script that fails on the second run
   is not an installer.
3. **Never `ln -sfn` onto an existing directory**: it nests the link inside instead of
   replacing the path. This is exactly how `~/.hermes/skills` became a real directory. Rename
   or remove first, then link.
4. **Back up before adopting**: `mv ~/.config/<app> ~/.config/<app>.bak` (with a timestamp),
   then link. Guarantees a manual rollback.
5. **List dependencies as data**, not prose: `packages.txt` (official) and `packages-aur.txt`
   (paru), so `pacman -Qq $(cat packages.txt)` reports exactly what is missing.
6. **Document the irreversible steps**: greeter theme, PAM, systemd units, fonts. Each needs
   its own line with the command and the reason.
7. **Audit after install**: `scripts/stow_audit.py --ignore hermes,shell,systemd` reports
   broken links, nested links (a directory containing a link to itself), and live files that
   shadow a repo file. The ignore list is the documented exception set — `config/hermes`
   installs to `~/.hermes`, `config/shell` is sourced piecemeal, `config/systemd` lands in
   `~/.config/systemd/user` paths of its own — so a clean run stays achievable.
8. **Prove it on a throwaway home**: `HOME=/tmp/freshhome ./install.sh` with the script
   honouring `$HOME`. If it hardcodes `/home/<user>`, it is not portable; fix that first.
9. **Write the README section last**, from the script you just ran, not from memory.

## Pitfalls

- **`ln -sfn src ~/path` where `path` exists as a directory**: creates `path/src`. Silent,
  and it looks like stow worked.
- **Copying instead of linking** in the install script: the repo stops being the source of
  truth and edits diverge immediately.
- **Hardcoding the username or `$HOME`** in paths, so the repo only installs on this machine.
- **Non-idempotent scripts** that append to a config file on every run.
- **Stow conflicts** (`.stow-local-ignore`, existing untracked files) resolved by hand with
  `mv` instead of `stow --adopt` deliberately, which then loses the file's history.
- **Dependencies in the README only**: nobody diffs prose against `pacman -Q`, and the
  reinstall fails at the first missing binary.
- **Publishing secrets**: `~/.hermes/.env`, `auth.json`, SSH keys, tokens in a dotfile the
  repo tracks. Check `git status` and `security_and_compliance_auditing` before publishing.

## Verification

```text
python3 <skill_dir>/scripts/stow_audit.py ~/.dotfiles/config --ignore hermes,shell,systemd && stow -n -v -t ~ <package>
```

No broken or nested links, `stow -n` reports no conflicts, and a fresh `HOME` install run
produces the same links as the current one.
