---
name: hermes_skills_library_maintenance
description: Use when wiping, seeding or syncing the Hermes skills repo.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: hermes
    tags: [Skills, Library, Git]
    related_skills: [skill-creator]
---

# Hermes skills library maintenance

Maintaining the user's skill library on this Arch/Hyprland box: counting, backing up, wiping, seeding and pushing the versioned copy.

## When to Use

- The user asks to count, back up, wipe, seed or push the skills library.
- Skills in the live tree and the `skills` branch worktree have drifted.

## Layout

- Live tree: `~/.hermes/skills` is a REAL directory, not a symlink. Hermes writes state dotfiles into it (`.hub/` index cache, `.locks/`, `.usage.json`, `.curator_ledger.jsonl`, `.bundled_manifest`) — those are runtime state, never skills.
- Versioned tree: branch `skills` of `my-archlinux`, checked out as a worktree at `~/.local/share/hermes/skills`; skills live under `config/hermes/skills/<category>/<name>/SKILL.md`.
- The two copies drift. The live tree is the source of truth for what Hermes actually sees; the worktree is what gets pushed.
- `skills` is an orphan branch: push with `git push origin skills`; never merge it into `development`.

## Count before reporting

```bash
find ~/.hermes/skills -name SKILL.md | wc -l
```

Subtract templates: a skeleton inside a skill's `templates/` directory (for example the one under `skill-creator`) matches the glob but is not a skill.

## Wipe to a clean library

1. Back up only the category dirs to `~/Documents/skills-backup-$(date +%F)/` (`cp -a` the category dirs, skip the hidden state dotfiles). Verify with a second `find ... -name SKILL.md | wc -l`.
2. In the worktree: `git rm -rq config/hermes/skills && git commit -m "chore(skills): clear the skill library for a fresh start" && git push origin skills`.
3. Clean leftovers: `git rm` leaves empty dirs and gitignored `__pycache__/*.pyc` behind, so `rm -rf config` in the worktree afterwards or the empty tree stays and `git status` is still clean while files linger.
4. In the live tree: `rm -rf` the category dirs only; leave the state dotfiles in place.
5. Verify: `find ~/.hermes/skills -name SKILL.md | wc -l` is 0 and, after `git fetch`, `git ls-tree -r --name-only origin/skills` lists only `README.md` and `.gitignore`.

## Report the residue honestly

Git history is not deleted by emptying the tree. Old skills survive in the `skills` branch history, in local-only branches (`skills-pending`), and in archive tags (`skills-archive-*`). Tell the user that; only a fresh orphan root force-pushed removes them from the remote.

## Rewrite history to drop old commits

When the user wants only the new-skill commits kept:

1. Make the wipe commit a new root: `NEWROOT=$(git commit-tree "$WIPE^{tree}" -m "<wipe commit message>")`, with `WIPE` the hash of the commit that emptied the tree.
2. Replay the new-skill commits on top: `git rebase --onto "$NEWROOT" "$WIPE" skills`. Check with `git log --oneline skills` and `git ls-tree -r --name-only skills~N`.
3. Force-push with protection: `git push --force-with-lease=skills:<old-head> origin skills`.
4. Delete every local ref that keeps the old tree alive (`git branch -D skills-pending`, `git tag -d skills-archive-*`), then `git reflog expire --expire=now --all && git gc --prune=now`, then `git fetch --prune origin`.
5. Verify the old tip is gone locally: `git cat-file -e <old-head>` fails. Remote orphans may linger in GitHub's cache until its own GC — say so.

## Validate the tree

The library gate needs PyYAML and the system `python3` may not have it; run it from the dotfiles repo with `uv run --quiet --with pyyaml python ~/.dotfiles/scripts/skills/validate-user-skills.py --all`. The Hermes advisory linter runs inside `skill_manage` on every write; for a full sweep, import `tools.skill_linter.lint_skill` with the hermes-agent venv python.

## Seeding new skills

Drop new skills into the worktree under `config/hermes/skills/` (or create them with skill_manage, which lands in the live tree), then sync the live dir and push the branch. The worktree README suggests symlinking `~/.hermes/skills` to the worktree; the user runs it as a real directory, so copy/move files rather than replacing the dir, and keep `.hub`/`.locks` out of git.
