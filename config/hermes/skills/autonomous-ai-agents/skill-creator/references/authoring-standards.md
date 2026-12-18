# Hermes skill authoring standards

Sources: hermes-agent repo AGENTS.md, `optional-skills/software-development/hermes-agent-skill-authoring`, `tools/skill_linter.py`, and this library's `scripts/skills/validate-user-skills.py`.

## Frontmatter

| Field | Rule |
| --- | --- |
| `name` | lowercase letters, digits, hyphens/underscores; ≤ 64 chars; identical to the directory name |
| `description` | ONE sentence, ≤ 60 chars, ends with a period. State the capability, not the implementation. "Use when ..." framing. Never repeat the skill name. Quote the value if it contains `: `. No marketing words (powerful, comprehensive, seamless, advanced, robust). |
| `version` | semver; new skills start at `0.1.0` |
| `author` | `Hermes Agent`, or `<Human Name> (<handle>), Hermes Agent` |
| `license` | `MIT` for personal skills |
| `platforms` | only when OS-bound (`[linux]`, `[macos]`, `[windows]`); omit for portable skills |
| `metadata.hermes.tags` | a few Capitalized tags |
| `metadata.hermes.category` | equals the parent directory when the tree is categorised |
| `metadata.hermes.related_skills` | only names that exist in the live tree |

Frontmatter must start at the first byte (`---`), with no BOM or blank line before it. It must parse as real YAML: a regex check does not catch `description: Use when X: Y`, and the loader then drops the skill silently.

## Size budgets

- `SKILL.md` body: target ~100 lines, total ≤ 150 in this library. Hermes hard cap is 100 000 chars; the advisory linter warns past 24 000 body chars.
- `SKILL.md` is loaded whole on activation and stays in context for the session, so every line is paid per turn.
- Deeper material goes to `references/<topic>.md` (one topic, roughly 100-150 lines each), `templates/`, `scripts/`, `assets/`.
- Support files are cited from `SKILL.md` with relative one-level paths; uncited files are flagged as orphans, missing ones as dangling references.
- No `README.md`, `CHANGELOG.md`, `install.sh`, `.env`, `.gitignore` inside a skill.

## Body section order

1. `# <Human Title>` + 2-3 sentence intro: what it does, what it does not, dependency stance.
2. `## When to Use` — concrete trigger phrases plus "Don't use for". Mandatory.
3. `## Prerequisites` — exact env vars, installs, credentials.
4. `## How to Run` — canonical invocation through Hermes tools.
5. `## Quick Reference` — flat command/endpoint list, no narration.
6. `## Procedure` — numbered steps, each ending in a checkable criterion.
7. `## Pitfalls` — limits, gotchas, things that look broken but are not.
8. `## Verification` — one check that proves the skill worked.

Omit a section only when it genuinely has no content.

## Hermes tools, not shell utilities

Name the native tools in backticks: `terminal`, `read_file`, `write_file`, `patch`, `search_files`, `web_search`, `web_extract`, `browser_exec`, `vision_analyze`, `delegate_task`, `execute_code`, `memory`, `skill_view`, `skill_manage`, `cronjob`, `image_generate`, `text_to_speech`.

Never name the shell utility a tool wraps: `read_file` not cat/head/tail, `search_files` not grep/rg/find/ls, `patch` not sed/awk, `write_file` not echo redirects or heredocs, `web_extract` not curl-to-scrape. Third-party CLIs are fine inside a script; prose still says invoke them through `terminal`.

## Knowledge-base skills (books, specs, large corpora)

- `SKILL.md` stays lean: central mental models and decision rules plus an index of every reference file with one-line "load this when ..." notes.
- One `references/` file per chapter or major topic; distill structure (frameworks, definitions, decision rules, anti-patterns, tables) with section refs; never reproduce passages.
- Inventory the source first; distill and write one unit at a time.
- Tell the reader to load a chapter with `skill_view(name, file_path="references/<file>")`.
- Fold new material into an existing skill rather than creating a near-duplicate.

## What the gates check

The advisory linter (`tools/skill_linter.py`, run by `skill_manage` on every write) flags: name format, name/dir mismatch, description length, marketing words, missing version/author/license/tags, author caps, invalid platforms, oversized body, shell-utility references in prose, missing When to Use, incident-log shape, dangling references, POSIX scripts without `platforms:`, forbidden files, reference sprawl.

`validate-user-skills.py --all` (library gate) adds: YAML parses, description ≤ 60, body ≤ 100 lines (target), total ≤ 150, every support file cited and none orphaned, `related_skills` resolves, no line duplicated across two skills.

## Curation rules

- If a line does not change the agent's behaviour, cut it; if the agent already succeeds without the skill, cut the skill.
- Match specificity to fragility: exact commands when order matters, goals and reasons when several approaches work.
- Pick a default, not a menu. Mention alternatives briefly.
- Write procedures, not one-off answers.
- Every correction made during a run becomes a Pitfalls line.
