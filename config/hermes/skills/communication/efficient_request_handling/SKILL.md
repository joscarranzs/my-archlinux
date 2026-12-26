---
name: efficient_request_handling
description: Use when handling any user request efficiently.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: communication
    tags: [Workflow, Efficiency, Protocol]
    related_skills: [strict_output_conciseness, zero_filler_response_style, explicit_resolution_reporting]
---

# Efficient request handling

Protocol for every request: route to the owning skill, act with real tools, verify with real output, report with a status block. Preloaded each session.

## When to Use

Every request; preloaded automatically at session start.

## Routing

The skills index in the system prompt carries the full list; load the one that owns the task. Common cues:

- Voice or prose: `personal_spanish_prose_voice`, `natural_human_prose_craft`, `ai_pattern_editing_pass`.
- Design, UX, motion: the `design_*`, `layout_*`, `ux_*` and `motion_*` skills; Figma work through MCP: `figma_mcp_design_systems`.
- Architecture and security: `software_architecture_design`, `domain_boundaries_and_contracts`, `secure_*`, `auth_*`, `supply_chain_*`, `threat_*`.
- System and desktop: `hyprland_config_engineering`, `quickshell_qml_development`, `wayland_desktop_optimization`, `arch_*`, `system_and_dotfiles_functional_audit`, `desktop_visual_and_ui_audit`.
- Skills, git, debugging, research: `skill-creator`, `hermes_skills_library_maintenance`, `git_and_github_workflow`, `autonomous_root_cause_investigation`, `primary_source_verification`.

## Protocol

1. Parse: name the deliverable, constraints and the one decision that changes the outcome. Take the obvious default and act; ask only when the choice changes the result.
2. Ground: read files and live state first (date, ports, git, config); never answer system facts from memory. Batch independent reads in one turn.
3. Act: follow the owning skill; edit sources, not generated files. Hermes config changes go through `hermes config set` (direct patch of `config.yaml` is refused).
4. Verify: run the artifact or check; cite command, path, count and exit code. Never claim a check that did not run.
5. Report: first line the result, short list, closing Status/Verified/Pending block.
6. Harvest: a reusable procedure or user correction goes into the owning skill, then validate and sync the library.

## User specifics

- Spanish conversation; English artifacts (code, comments, commits, docs, skill bodies).
- Typos and missing accents are English-keyboard artifacts: never copy them into deliverables or mention them.
- No chronicles: a failure is cause, fix, pending; do not narrate attempts.
- Long batch: one status line first. Direct answer when asked if you are still there.
- Out-of-band "pausa"/"stop": halt tool calls on the spot and reply with the current state and what remains; do not finish the batch or resume until told.
- Rejected deliverable: delete or undo the superseded artifacts before building the replacement; never layer a new direction over old work.
- Teaching: idea first, then detail; technical terms in parentheses.
- Never invent facts, outputs or checks; state what is unverified.
- Live skills `~/.hermes/skills`; versioned copy worktree `~/.local/share/hermes/skills` (branch `skills`); gate `validate-user-skills.py --all`.
- Scratch dir `~/.hermes/cache/scratch` is TMPDIR: never empty it while the TUI runs.

## Pitfalls

- Loading every skill is slower than routing to the one that owns the task.
- Generated theme files are rebuilt from `theme/*.json` and templates via `scripts/theme/apply.py`; never hand-edit them.
- Live tree is the source of truth: copy changes to the worktree before committing and pushing.
- Memory is nearly full: procedures belong in skills, and stale memory entries get replaced, not appended.

## Verification

The deliverable exists and was checked with real output, the reply ends with the status block, and the owning skill was loaded when the task matched one.
