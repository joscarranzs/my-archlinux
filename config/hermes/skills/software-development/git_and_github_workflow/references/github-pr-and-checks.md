# GitHub PRs, reviews and CI checks

Uses the GitHub CLI (`gh`); check login with `gh auth status`.

## Create and update a PR

```bash
gh pr create --fill --base <base>                 # title/body from commits
gh pr create --draft --title "<type>(<scope>): <summary>" --body-file <file>
gh pr view --json number,state,isDraft,statusCheckRollup,reviewDecision,mergeable
gh pr edit <number> --add-label <label>
gh pr ready <number>                              # mark ready for review
```

- Title follows Conventional Commits; with squash merge it becomes the base commit.
- Link issues in the body: `Closes #12` or `Fixes #12` auto-close on merge; `Refs #12` only references.
- One logical change per PR; split unrelated refactors into their own branch.
- Follow-up commits pushed to the same branch update the PR automatically.

## Read, comment and review

```bash
gh pr view <number> --comments
gh pr review <number> --approve --body "<text>"
gh pr review <number> --request-changes --body "<text>"
gh pr comment <number> --body "<text>"
gh api repos/<owner>/<repo>/pulls/<number>/comments
```

- Reply to each review thread with the fix, resolve it, and re-request review.
- Line-level comments go through the API with `commit_id`, `path`, `line` and `body`.

## CI checks

```bash
gh pr checks                                  # table, non-zero if failing
gh pr checks --watch --fail-fast              # wait, stop on first failure
gh pr checks --required --json name,state,bucket
gh run list --branch <branch> --limit 10
gh run view <run-id> --log-failed             # failed steps only
gh run rerun <run-id> --failed                # re-run failed jobs
```

- Exit codes of `gh pr checks`: 0 all pass, 1 failure, 8 checks still pending. 8 is not a failure.
- `--json` adds `bucket`: pass, fail, pending, skipping or cancel.
- Checks come from GitHub Apps and Actions with logs and annotations; commit statuses are the simpler external-service kind.
- Required checks on a protected branch must pass before merge, but a skipped required check reports success and does not block — treat skips as suspect.
- A red check is fixed with a new commit on the branch; amending or force-pushing after review restarts checks and review.

## Merge and clean up

```bash
gh pr merge <number> --squash --delete-branch
gh pr merge <number> --merge --delete-branch
gh pr merge <number> --rebase --delete-branch --auto
```

- Match repo policy: squash gives one commit per PR and discards individual commits; merge preserves them; rebase keeps them without a merge commit.
- `--auto` merges once required checks and approvals pass, still respecting branch protection.
- After merge: `git switch <base>`, `git pull`, `git fetch --prune`, `git branch -d <branch>`.
- Never disable protections or required checks to force a merge through.
