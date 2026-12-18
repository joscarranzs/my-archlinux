---
name: skill-creator
description: Use when authoring, revising or pruning a Hermes skill.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: autonomous-ai-agents
    tags: [Skills, Authoring, Workflow]
    related_skills: [hermes_skills_library_maintenance]
---

# Skill Creator

Turns a workflow that already works into a reusable Hermes skill, and fixes skills that trigger wrongly or bloat. Covers personal skills in `~/.hermes/skills/`; it does not cover pushing or syncing the library (see `hermes_skills_library_maintenance`).

## When to Use

- The user asks to create, update, split or delete a skill, or "save this as a skill".
- A hard task just finished and its procedure will repeat.
- A skill exists but does not trigger, or fires when it should not.

Don't use for: in-repo bundled skills (write those with `write_file` in the hermes-agent repo); library sync or push.

## Prerequisites

None. `skill_manage` writes to the live tree and returns lint findings on write; the library gate is `~/.dotfiles/scripts/skills/validate-user-skills.py` (needs PyYAML: run it with `uv run --with pyyaml python`).

## Procedure

1. **Harvest real material first.** Ground the skill in commands that actually ran, corrections the user made, file paths and failures, not generic advice. Write down the concrete steps before drafting.
2. **Scope one coherent unit.** One skill = one workflow. If its core content is "load skill X instead", it is a router: don't write it.
3. **Name and description.** Name: lowercase-hyphen, identical to the directory. Description: one sentence ending with a period, **≤ 60 characters**, framed "Use when ..."; no colon unless the whole value is quoted; no skill name, no marketing adjectives. Count the characters before saving.
4. **Write the lean body** from `templates/SKILL.template.md`: title + 2-sentence intro, When to Use, Prerequisites, How to Run, Procedure (numbered, checkable), Pitfalls, Verification. Target ≤ 100 lines. Include only what the agent would get wrong alone: exact commands, paths, gotchas, constraints.
5. **Push depth out.** Long tables and schemes go to `references/`; skeletons to `templates/`; repeated parsers to `scripts/`. Cite each file at the moment it is needed ("read `references/authoring-standards.md` when ..."). Never orphan a support file.
6. **Create with `skill_manage`** (`action='create'`, then `write_file` for support files, all in one call). Later edits: `patch`, not rewrite. Category directory follows the domain, not the tool's mood.
7. **Gate it:** fix every lint finding `skill_manage` returns, then `uv run --with pyyaml python ~/.dotfiles/scripts/skills/validate-user-skills.py --all` must say OK. `hermes skills list` shows the row. A new skill is visible from the next message or session, not the cached index.
8. **Use it, then tighten.** Run the real task with the skill loaded. Every wrong step becomes a Pitfalls line; every instruction that changed nothing gets deleted. For triggering, follow `references/description-and-evals.md`.

## Pitfalls

- An unquoted `: ` in `description` breaks YAML; the loader then skips the skill silently. Quote the value.
- Description past 60 chars is clipped in the system-prompt index and never routes — not cosmetic.
- Name the Hermes tools in backticks (`read_file`, `search_files`, `patch`, `terminal`), never the shell utilities they wrap.
- Lines copied verbatim into a second skill fail the duplication gate; a shared fact belongs to one owner and is cited.
- Skills do not ship `README.md`, `CHANGELOG.md` or `.gitignore`; the linter flags them.
- Don't narrate incidents ("PR #123 broke it"); state the rule and the why.

## Verification

The library validator reports OK, `skill_manage` returned no lint findings, `hermes skills list` lists the skill with the exact ≤ 60-char description, and one real task run followed the body without wasted steps.
