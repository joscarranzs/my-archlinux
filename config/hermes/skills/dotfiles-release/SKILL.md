---
name: dotfiles-release
description: "Use when shipping ~/.dotfiles: PR, squash merge, realign."
version: 1.0.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [git, release, dotfiles, pull-requests]
    category: software-development
    related_skills: [github, hermes-plugin-craft]
---

# Shipping a dotfiles change

## When to Use

- The user asks to commit, push, open a PR or "sync development" in `~/.dotfiles`.
- A plugin, script or theme change is ready and needs to reach `master`.
- `development` and `master` have drifted and someone has to reconcile them.

Repo: `~/.dotfiles`, remote `origin` = `joscarranzs/my-archlinux` (SSH).
Long-lived branches: `master` (default) and `development` (working branch).
Backup is **remote tags**, not branches. No CI exists (`.github/workflows/` is
absent), so nothing gates a merge but the evidence in each commit.

## 1. Inspect before you announce

```bash
cd ~/.dotfiles && git fetch origin -q
git log --oneline origin/master..origin/development
```

This branch regularly carries **more than your commit**. Twelve commits once
sat unshipped because the post-merge realign was skipped. Never describe a PR
as "my change" without this list; if it holds unrelated work, say so and ask
whether to bundle (release train), cherry-pick onto a topic branch, or split.
Bundling is the only option where "realign development" does not destroy work.

## 2. Commit

English, conventional commits, scope = area (`feat(plugin):`, `fix(quickshell):`).
Body explains *why*, the trap that was hit, and the verification; wrapped at 72.
Never commit Spanish text, `__pycache__`, or a corpus of benchmark binaries.

## 3. Pull request

```bash
gh pr create --base master --head development --title "..." \
  --body-file /path/body.md
```

Body sections, in this order: `## Problem`, `## Change`, `## Verification`,
`## Risks`. When bundling several commits, group `## Change` by area (theme,
plugins, scripts, quickshell) and describe each from its own commit message —
not from memory. `## Verification` names only what was actually run; say
plainly which suites were *not* re-run and that no CI gates the merge.
Title: the leading verb covers the bulk (`feat:` when most of it is new work).

## 4. Squash merge, keep the branch

```bash
gh pr merge <N> --squash          # no --delete-branch: development is long-lived
gh pr view <N> --json state,mergeCommit --jq '.state, .mergeCommit.oid'
```

Never report merged before `state == MERGED`.

## 5. Realign development — the destructive step

Compare **trees**, not SHAs: a squash merge rewrites history, so the tips differ
even when nothing was lost.

```bash
git fetch origin -q
[ "$(git rev-parse origin/master^{tree})" = "$(git rev-parse origin/development^{tree})" ] \
  && echo identical || echo DIFFERENT
```

- Identical → `git checkout development && git reset --hard origin/master &&
  git push --force-with-lease origin development`.
- Different → **stop**. The squash dropped something; investigate before any
  force-push. `--force-with-lease` alone is not enough here: it leases the ref,
  not the intent.

Then verify all three refs agree:

```bash
git rev-parse HEAD origin/master origin/development && git status -sb
```

## Pitfalls

- `gh` in this shell prints `hint: … gh event listen …` noise on some commands;
  filter with `grep -v '^hint:\|^    gh event\|^  -'` when parsing output.
- `git reset --hard` here is expected, not an accident — but only after the tree
  comparison proves it is a no-op in content.
- Push only after the user asks. Default is local commit + report the SHA.
