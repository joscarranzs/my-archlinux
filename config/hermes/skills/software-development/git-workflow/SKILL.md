---
name: git-workflow
description: Use when committing, pushing, or fixing git state in a repo.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Git, Workflow, Version-Control, Safety]
    category: software-development
    requires_toolsets: [terminal, file]
---

# Git workflow

Committing, branching, rebasing, pushing and undoing across any repo on this machine:
the dotfiles repo, the skills worktree, a project checkout. It does not design a branching
policy for a team or run CI; it keeps the local repo honest and the push verified.
Stdlib only (`scripts/git-preflight.py`).

## When to Use

- "commitea esto", "súbelo", "haz un PR", "arregla el rebase", "deshaz el último commit"
- Before any commit or push in a repo you have not inspected in this session.
- A branch is ahead/behind, a conflict appeared, or a worktree is in the way.
- Something was committed to the wrong branch or with the wrong message.

## Prerequisites

- `git` on PATH; `gh` authenticated over SSH (`gh auth status`) for PR work.
- Run the audit through the `terminal` tool:
  `python3 <skill_dir>/scripts/git-preflight.py <repo> [--require-clean]`.

## How to Run

```text
/git-workflow commit the theme fix in ~/.dotfiles and push development
```

Always start with the preflight; it is read-only and prints everything the commit needs.

## Quick Reference

| Need | Command |
|---|---|
| Full state audit | `python3 scripts/git-preflight.py <repo>` |
| Dirty state | `git -C <repo> status --short --branch` |
| Branch vs upstream | `git -C <repo> rev-list --left-right --count @{u}...HEAD` |
| This repo's history | `git -C <repo> log --oneline -10` |
| Worktrees | `git -C <repo> worktree list` |
| What a commit changed | `git -C <repo> show --stat <sha>` |
| Undo a pushed commit | `git -C <repo> revert <sha>` |

## Procedure

1. **Audit first.** `git-preflight.py <repo>` prints root, branch, upstream divergence,
   dirty files, worktrees and the last commits. On a `git` failure it exits 2: fix the
   path before touching anything.
2. **Match the repo's commit style, not a style you like.** Read `log --oneline -10`:
   here it is Conventional Commits, lowercase scope, English, imperative verb, and a
   `(#N)` suffix when the change came through a PR
   (`fix(theme): move launcher label metrics into the template`). Never guess a prefix.
3. **Stage by path.** `git add <paths>` — not `-A` — so unrelated edits do not ride along.
   Confirm with `git diff --cached --stat`, then read `git diff --cached` before writing the
   message; the diff is the source of truth, not your memory of the edit.
4. **Commit with a one-line summary under ~72 chars**, body only when the *why* is not
   obvious from the diff. No co-author trailers unless asked.
5. **Push and verify, always.** `git push origin <branch>`, then
   `git fetch -q origin <branch> && git rev-parse HEAD origin/<branch>` — both hashes must
   match. A push that printed nothing is not a verified push. When the commit adds or moves
   files, read the remote tree too (`git ls-tree -r --name-only origin/<branch> | grep -c
   <pattern>`): equal hashes prove the commit landed, not that the content you meant is in it.
6. **PRs over SSH via `gh`**: `gh pr create --fill --base <default>` only after the push
   verifies; `gh pr checks <n>` for the state. Do not force-push a branch under review.
7. **Report** the commit sha, the branch, and whether the push is verified.

## Pitfalls

- **Two worktrees, one repo.** `~/.dotfiles` holds `development` and
  `~/.local/share/hermes/skills` holds `skills`; a branch already checked out elsewhere
  cannot be checked out again. `git worktree list` before `checkout -b`.
- **`--hard`, `clean -fd`, `checkout -- .` destroy uncommitted work irreversibly.**
  Print `git clean -nd` or `git diff --stat` first, and say what will be lost.
- **`git add -A` commits secrets.** `.env`, `auth.json` and tokens live next to configs
  here; the preflight fails on staged `sk-`, `ghp_`, `AKIA`, `PRIVATE KEY`, and on any
  staged `.env*`. Name the env var, never paste the value.
- **Fixup on a pushed commit needs a force.** Prefer `git revert`; if the branch is yours
  and unreviewed, `--force-with-lease` and never bare `--force`.
- **`@{u}` is the last fetch, not the remote.** ahead/behind counts, and any "nothing pending"
  answer, describe the cached ref: `git fetch -q origin <branch>` first, then count, then report.
- **Global pager is `more`** on this box: wrap long git commands in `git --no-pager`
  inside scripts, or they block.
- **Rebase conflicts**: `git diff --name-only --diff-filter=U`, resolve, `git add`, then
  `git rebase --continue`; `git rebase --abort` is always free.
- **Detached HEAD** from checking out a tag or a remote branch: `git switch -c <branch>`
  before committing, or the commit is orphaned.

## Verification

```text
python3 <skill_dir>/scripts/git-preflight.py <repo> && git -C <repo> status -sb
```

Preflight exits 0 on a clean audit, 1 when the staged diff carries a secret or the tree is
dirty under `--require-clean`, and 2 when the path is not a repo; `status -sb` then shows
the branch line with no divergence after a verified push.
