# Hermes user skills

Orphan branch: its history holds only the editable skills tree, kept out of the
desktop configuration history on purpose. Reset to a single root commit on
2026-12-09; the dropped library survives only in the local tag
`skills-archive-2026-12-09`.

## Layout

- `config/hermes/skills/<category>/<name>/SKILL.md` — the compact skill body.
- `references/`, `templates/`, `scripts/` — depth loaded on demand, never pasted
  into the body.

## Attach it to Hermes

```bash
git worktree add ~/.local/share/hermes/skills skills
rm -rf ~/.hermes/skills
ln -sfn ~/.local/share/hermes/skills/config/hermes/skills ~/.hermes/skills
```

`rm -rf` first is deliberate: `ln -sfn` onto a real directory nests the link
inside it. Hermes reads `~/.hermes/skills`, so the symlink, not a copy, is what
keeps edits in this branch.

## Edit and verify

```bash
python3 ~/.dotfiles/scripts/skills/validate-user-skills.py \
  --tree ~/.local/share/hermes/skills/config/hermes/skills
hermes skills list
```

Bodies stay short; depth goes into `references/`. Everything in English except
the user-facing prose. Conventional Commits: `feat(skills): ...`, `fix(skills): ...`,
`docs(skills): ...`. Push with `git push origin skills`; never merge this branch
into `development`.
