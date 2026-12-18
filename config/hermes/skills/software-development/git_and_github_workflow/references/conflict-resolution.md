# Rebase, merge and conflict resolution

## Rebase or merge

| Situation | Use |
| --- | --- |
| Branch is local, never pushed or shared | Rebase onto the base: linear history, no merge commit |
| Branch is pushed or a reviewer is reading it | Merge the base in, or coordinate a force-push; do not rewrite what others pulled |
| Repo mandates merge commits | `git merge --no-ff` |
| Repo mandates linear history | Rebase, or squash merge at integration |
| Sync with a rebasing repo | `git fetch --prune`, then `git pull --rebase` |

The Git Book rule: rebase commits that never left your machine; never rebase public commits someone may have based work on.

## Conflict flow (rebase)

```bash
git log -1 --oneline --decorate          # confirm HEAD is the failed step
git diff --name-only --diff-filter=U     # unmerged files
# edit each file, run tests
git add <resolved-file>
git rebase --continue
# or abort the whole rebase:
git rebase --abort
```

## Conflict flow (merge)

```bash
git status                               # shows both modified
git diff --name-only --diff-filter=U
# edit, run tests
git add <resolved-file>
git commit
# or:
git merge --abort
```

Conflict markers: `<<<<<<< HEAD` is the side already in place (during a rebase, the upstream base); `>>>>>>> <commit>` is the incoming side (during a rebase, your replayed commit). Keep both intents where they do not clash, drop one only with a stated reason, and never leave markers in a file.

## Make conflicts cheap

- Enable `git config rerere.enabled true` so resolved hunks replay automatically; `git rerere status` and `git rerere diff` show what is pending.
- Small commits and frequent rebases conflict less than long-lived branches.
- `git log --merge --oneline` lists commits that touched the conflicted paths.
- After resolving, re-run the build and tests CI runs; a textually clean merge can still be semantically broken.

## Recovery

- `git reflog` lists prior branch tips; `git reset --hard <sha>` restores one (only with deliberate intent).
- `ORIG_HEAD` points at the pre-merge or pre-rebase tip.
- `git cherry-pick <sha>` replays a commit that ended on the wrong branch.
- Do not run `git gc --prune=now` while recovering, and do not delete the worktree.
