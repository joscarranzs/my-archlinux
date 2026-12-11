# Skill library management

## Inventory

- `hermes skills list` — every skill with `source` (`builtin` / `hub` / `local`) and status.
- `hermes skills inspect <name>`, `list-modified`, `diff` — see how a bundled copy differs from stock.
- `hermes skills check` / `update` / `audit` — hub-installed skills only.

## Removing bundled skills for good

```bash
hermes skills opt-out --remove --yes   # marker + delete pristine bundled skills
hermes skills opt-in                   # undo the opt-out
hermes skills uninstall <name>         # one hub-installed skill
hermes skills repair-official / reset  # restore a bundled skill
```

- `opt-out` writes `<HERMES_HOME>/.no-bundled-skills`; the installer, `hermes update` and any direct
  sync honour it, so deleted skills stay gone. Without `--remove` nothing on disk is touched; with
  it, only pristine bundled skills are removed — user-modified, hub and local ones are kept and the
  command reports how many it kept.
- Back up before a bulk wipe (`tar czf "$HERMES_HOME/backups/skills-$(date +%F).tar.gz" -C
  "$HERMES_HOME" skills`) and delete the snapshot and `.curator_backups/` once the user confirms they
  want the library gone. A hidden copy the user did not ask for is not a safety net, it is a
  disagreement with an explicit instruction.
- After the wipe, `hermes skills list` should report the expected count and `hermes curator status`
  prints `no curator-managed skills` when nothing local is left.

## What the curator actually does

Two phases per run (it is idle-triggered, not cron: last run older than `interval_hours` and the
agent idle past `min_idle_hours`):

1. **Deterministic transitions, no LLM, no tokens.** `active → stale` after `stale_after_days`,
   `stale → archived` after `archive_after_days` (defaults 14 / 30), back to `active` on use. Pinned,
   cron-referenced and content-locked skills are skipped; a never-used skill anchors on `created_at`
   so it cannot self-archive at birth. Worst case is **archive** into `skills/.archive/` — it never
   deletes.
2. **Optional LLM consolidation fork** (`curator.consolidate`, off by default; `hermes curator run
   --consolidate` for one pass). Its job is umbrella-building: `skill_manage create` a class-level
   skill, `patch` it, move `references/` across, then `delete` (archive) the absorbed siblings.

Scope: only local skills whose usage record carries `created_by: agent`. That field is an **opt-in
management flag, not authorship proof** — `hermes curator adopt <name>` hands it a hand-made skill;
bundled and hub skills are never managed unless `curator.prune_builtins` is set.

Safety: a `tar.gz` snapshot before every real run (`.curator_backups/`), a per-mutation ledger, and
`hermes curator rollback` to restore a snapshot or a single entry. `hermes curator run --dry-run`
previews without mutating.

One-line answers worth memorising: *creates* — yes, but only umbrellas that absorb existing skills,
and only with the LLM pass on; *edits* — only that same pass, never the deterministic sweep.

## Where skills live

- `<HERMES_HOME>/skills/<category>/<name>/SKILL.md`, plus `references/`, `templates/`, `scripts/`.
- `skills.external_dirs` mounts extra trees read-only; creation always writes to the local store.
- Keeping the store in git (orphan branch + worktree) requires a symlink at `<HERMES_HOME>/skills`.
  `ln -sfn` pointed at an existing **directory** nests the link inside it instead of replacing it —
  rename or remove the directory first.
- Telemetry sidecar `skills/.usage.json`; scheduler state `skills/.curator_state`; opt-out marker
  `<HERMES_HOME>/.no-bundled-skills`.
