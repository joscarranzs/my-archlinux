---
name: skill-creator
description: Use when a flow or request should become a skill.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Skills, Authoring, Meta, Workflow]
    category: autonomous-ai-agents
    requires_toolsets: [terminal, file]
---

# Skill Creator

Turns a repeated procedure, a concrete example, or a written instruction into a skill
that loads on demand in Hermes: frontmatter that survives the 60-char index, a body with
executable steps, and a check that proves it. It does not install third-party skills
(`hermes skills install`) and it does not distill whole documents. Stdlib only.

## When to Use

- "crea una skill para X", "guarda esto como skill", "automatiza este flujo"
- The same five-step procedure has been done by hand more than once.
- A correction or preference should survive future sessions, but only for one kind of work.
- An existing skill is close but stale or wrong — this skill updates it instead of forking it.
- After a session that went well and the user asks to keep the method, not the result.

## Prerequisites

- `skill_manage` (create / patch / write_file) and `skill_view` are available.
- The validator ships with this skill, as `scripts/check_skill.py`; for another skill run it by
  absolute path, because a relative one resolves inside the skill under review.
- The skills root is writable: `<HERMES_HOME>/skills` (`~/.hermes/skills` on a default profile).

## How to Run

Invoke the slash command with the flow in the same message:

```text
/skill-creator turn the release triage I just did into a skill
```

With no flow (`/skill-creator`), interview first: trigger phrases, exact inputs,
exact outputs, and the command that proves it worked. Three questions maximum, and only
for what the request does not already answer.

## Quick Reference

| Need | Do |
|---|---|
| New skill | `skill_manage` action=create |
| Add a reference, script, template | `skill_manage` action=write_file (`references/`, `scripts/`, `templates/`, `assets/`) |
| Fix one line | `skill_manage` action=patch |
| Read the result | `skill_view(name)`, then `skills_list` |
| Validate the file | `terminal`: `python3 <HERMES_HOME>/skills/autonomous-ai-agents/skill-creator/scripts/check_skill.py <skill_dir>` |

## Procedure

1. **Extract the contract before writing.** Trigger phrases, exact inputs, exact
   outputs, and one command that proves success. If the flow just ran in this session,
   take the commands verbatim from the transcript — real flags, real paths. For a CLI,
   `--help` on the installed version outranks its docs page: quote the flags from the binary
   that is actually there, and note the version the skill was written against.
2. **Fold in, don't duplicate.** `skills_list`, then `skill_view` on any candidate. If a
   skill already covers the topic, extend it with `skill_manage` patch or write_file.
   A near-duplicate splits routing between two skills and both go stale.
   For a batch (a user hands 5–15 related skills at once): map each requested item onto the
   existing library, say which ones are already ~60% covered, fold those into the owning skill
   as steps/pitfalls, and create only the rest. Every new skill needs a trigger that a
   neighbour does not also satisfy — two skills answering "petición vaga" compete for the same
   turn and both get worse. Report the fold table before writing anything. Organise the batch by
   the OUTPUTS the user must produce (a page, a deck, a video, a diff), not by the source
   product's feature tree: one HTML source can carry three deliveries, while a skill per UI tab
   is a library nobody can route.
3. **Pick the layout.**
   - One procedure, no code → SKILL.md only, ~100 lines.
   - Deterministic code you would otherwise retype → `scripts/`, invoked from the body.
   - Large prose corpus → lean SKILL.md index plus one `references/` file per topic,
     each described with "load when …".
   - Reusable skeleton → `templates/`.
4. **Write the frontmatter to the house standard, exactly.**
   - `name`: lowercase, digits, `-._`, starts alphanumeric, ≤64 chars.
   - `description`: ONE sentence, ≤60 characters, ends with a period, no marketing
     adjectives, never repeats the skill name. The skill index loads it every session
     and clips at 60, so anything past that never routes. Count it, don't eyeball it — 60 is the
     ceiling, not a target: landing exactly on it leaves no room for the next one-word edit.
   - `version: 1.0.0`, `author: Hermes Agent` (never the local user or OS name),
     `metadata.hermes.tags` capitalized and few.
   - `platforms:` only when the skill uses OS-bound primitives; otherwise omit.
5. **Create, then fill.** `skill_manage` create with the SKILL.md, then write_file for
   each supporting file. Start from `templates/SKILL.md` so section order matches. A create
   returns `lint_warnings` (author caps, dangling references) — fix them in the same turn
   rather than leaving a half-conforming skill behind.
6. **Verify against the real thing**, in this order:
   - `check_skill.py` at its absolute path (it ships with this skill, not with the skill under
     review) prints `OK` and exits 0.
   - `skill_view(name)` parses the frontmatter and `linked_files` lists every support file.
   - Confirm it is reachable and its command resolves — a skill hidden by a toolset gate or
     invoked by a wrong slug is invisible in practice. Recipe in `references/verification.md`.
   - Run one step of the procedure for real. A skill never executed is a draft.
7. **Hand back the handle**: absolute path, the slash command (`/<name>`), and what is
   still unverified.

## Pitfalls

- **Description over 60 characters.** It looks fine in the file and is silently cut in
  the index; the skill never triggers. `check_skill.py` is the guard.
- **Calling the validator as `<skill_dir>/scripts/check_skill.py`.** That path is this skill's
  own script and does not exist inside the skill being checked, so the check dies with ENOENT
  on a skill that is fine. Use the absolute path from Quick Reference.
- **`requires_toolsets` takes toolset names, not tool names.** `file`, `terminal`, `search`,
  `code_execution`, `coding` are toolsets; `files`, `patch`, `skills` are tools and are not
  valid there. A name that does not match hides the skill from the prompt index with no error
  and no lint warning — it looks created and never triggers. Verify with the builder's own
  filter before calling the batch done (`references/verification.md`).
- **A container path in the body is not a support file.** Writing another repo's script as
  `scripts/<other-repo>/x.py` makes `check_skill.py` demand that file inside this skill; prefix
  outside paths (`./scripts/...`, `~/.dotfiles/scripts/...`) so the relative-path check keeps
  meaning.
- **Writing the skill from memory of the flow.** Re-read the actual commands first;
  invented flags are worse than no skill at all.
- **Skills for one-offs.** If it will not repeat, it is memory or a note, not a skill.
- **Router skills** that only point at other skills are rejected by the house standard.
  A knowledge-base index over its OWN `references/` is the one exception.
- **`/name` is not always the skill name.** Slash commands are slugified: a skill called
  `code_review_and_critique` is invoked with `/code-review-and-critique`. Write the slug in
  every example, or the user types a command that does not exist.
- **Scripts that infer completeness.** A generated surface consumes only the tokens it needs
  (two colours in a compositor theme, a 256-colour cube in a terminal theme), so an
  "every token present" check reports drift on correct output. Assert the expectations you
  name (`--key surface.border`) and leave "is everything regenerated" to the generator's own
  `--check`.
- **A check that reports on a failure it cannot see.** A page count catches a split or merged
  slide, not text overflowing a fixed-height one; a structure pass catches form, not meaning.
  Name the blind spot in the script's output and in the skill text, then run the check once on
  a case that must FAIL: if it goes green, the claim is wrong, not the fixture. An over-claiming
  validator is worse than none, because the green check gets trusted.
- **Building on the user's uncertain name for a feature.** When they say "slow motion or
  something like that", resolve the product's own term first — its docs, its `--help`, its
  editor menu — and use that in the body and in the triggers. A skill written around a guessed
  name sends the next agent looking for an API that does not exist, and its trigger misses the
  real one.
- **Secrets in the body.** Name the env var, never the value.
- **`references/` files nothing points at.** The body must say when to load each one,
  or it costs disk and never loads.

## Verification

```text
python3 ~/.hermes/skills/autonomous-ai-agents/skill-creator/scripts/check_skill.py <skill_dir>
```

Exits 0 and prints `OK <path>` when the name, the 60-char description, the section
skeleton, the support-file links and the secret scan all pass. Warnings do not fail.
