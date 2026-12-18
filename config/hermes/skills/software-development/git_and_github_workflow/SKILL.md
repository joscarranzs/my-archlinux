---
name: git_and_github_workflow
description: Use when committing, rebasing, merging or opening a PR.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Git, GitHub, Workflow, CI]
---

# Git and GitHub Workflow

Takes a change from a dirty working tree to a merged pull request: branches, atomic Conventional Commits, rebase or merge with conflict resolution, and CI checks gating the merge. Assumes `git` and `gh` are installed; commands run through the `terminal` tool.

## When to Use

- The user asks to commit, branch, rebase, merge, resolve conflicts, open or update a PR.
- CI is failing on a PR, or a merge is blocked by checks or review.
- Before integrating changes into a shared branch.

Don't use for: authoring GitHub Actions workflows; rewriting the public history of a shared branch without explicit approval.

## Prerequisites

`git` and `gh` on PATH; `gh auth status` logged in for any GitHub operation. Never print or commit tokens.

## How to Run

Inspect, change, verify, then push. Conflict handling lives in `references/conflict-resolution.md`; PR and CI commands in `references/github-pr-and-checks.md`; PR body in `templates/PR-body.md`.

## Quick Reference

```bash
git status -sb && git branch --show-current && git log --oneline -5
git fetch --prune && git switch -c <type>/<slug> origin/<base>
git add -p && git diff --cached --stat
git commit -m "<type>(<scope>): <summary>"
git rebase -i --autosquash origin/<base>      # unshared history only
git push -u origin HEAD
gh pr create --fill --base <base>             # add --draft if not ready
gh pr checks --watch --required               # exit 0 pass, 8 pending
gh pr view --json number,state,statusCheckRollup,reviewDecision
gh pr merge --squash --delete-branch          # match repo policy
```

## Procedure

1. **Read the state first.** `git status -sb`, current branch, last commits. Know what is staged, untracked or already pushed before touching history.
2. **One branch per change.** Name `<type>/<slug>` and start from the updated base (`git fetch --prune`). Never commit directly on the base branch.
3. **Atomic commits.** One logical change per commit, staged by hunk when a file mixes concerns (`git add -p`, then `git diff --cached --stat`). Title `<type>(<scope>): <imperative summary>` in Conventional Commits (`feat`, `fix`, `docs`, `refactor`, `perf`, `test`, `chore`, `ci`, `build`); body explains why; footer `Refs: #123` or `Closes: #123`; breaking change marked with `!` after the type or a `BREAKING CHANGE:` footer. Repair an unpublished commit with `--amend` or `git commit --fixup=<sha>` plus autosquash rebase, never by piling "fix typo" commits.
4. **Sync without rewriting shared history.** Rebase your unshared branch onto the base; merge when the branch is already shared or the repo forbids rebase. Resolve conflicts per `references/conflict-resolution.md`, finish with `git rebase --continue`, and re-run the tests the build runs.
5. **Prove it before pushing.** Run the project's tests, linter and build locally; read `git diff origin/<base>...HEAD` for stray files. Then `git push -u origin HEAD` (later `git push --force-with-lease` only after rebasing an unshared branch).
6. **Connect the PR.** Fill `templates/PR-body.md`: why, what changed, issue link (`Closes #N`), test evidence, risk. Keep the PR to one logical change; its title follows Conventional Commits because squash merge uses it. Use `--draft` while work continues.
7. **Wait for checks and review.** `gh pr checks --watch --required` must pass (exit 0); a failure is fixed in a new commit pushed to the branch, not ignored. Read failing logs with `gh run view <id> --log-failed`. Address every review thread and re-request review after changes.
8. **Integrate and clean up.** Merge per repo policy (`--squash` for linear history, `--merge` or `--rebase` if mandated), delete remote and local branch, `git fetch --prune`, and confirm the base contains the change (`git log --oneline -1 origin/<base>`).

## Pitfalls

- A skipped required check reports success on GitHub; a skip hiding a real failure is not a green build.
- `--force` overwrites other people's commits; use `--force-with-lease`, and only on branches you own.
- Rebase rewrites SHAs: anyone holding the branch must reset or pull with rebase.
- With squash merge only the PR title and body survive; individual commits are discarded.
- Don't bypass hooks with `--no-verify` or `skip-checks: true` unless the user asks for it explicitly.
- A botched rebase or merge is recoverable: `git rebase --abort`, `git merge --abort`, and `git reflog` to find the pre-rewrite tip.

## Verification

`git status -sb` is clean and in sync with its remote, every commit is atomic and Conventional, the PR body links the issue, and `gh pr checks` exits 0 with the required checks passing before the merge.
