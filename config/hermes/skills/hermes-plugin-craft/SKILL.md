---
name: hermes-plugin-craft
description: "Use when building a Hermes plugin: hooks, config, validate."
version: 1.0.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [hermes, plugins, hooks, tokens, context]
    category: software-development
    related_skills: [hermes-agent, dotfiles-release]
---

# Building a Hermes plugin

## When to Use

- Creating a plugin that adds hooks, commands or tools to Hermes.
- A plugin loads but does not fire, or its settings are ignored.
- Shrinking context or tool output without breaking the tools themselves.

Layout: `~/.dotfiles/config/hermes/plugins/<name>/` (source of truth, git-tracked)
plus a symlink in `~/.hermes/plugins/<name>`. `plugin.yaml` + `__init__.py` with
`register(ctx)` is the minimum; `tests/`, `scripts/`, `README.md` alongside.

## Seams worth knowing

| Hook | Fires | Use for |
|---|---|---|
| `transform_tool_result` | any tool, before the result enters context (`tool_name`, `args`, `result`) | the only seam that sees `search_files`, `read_file`, MCP, connectors |
| `transform_terminal_output` | bounded foreground capture + background `process_manage` polls | `command`, `output`, `returncode` |
| `pre_llm_call` | once per turn before the loop; returns `{"context": ...}` | inject a rule block **only when the marker is absent from history**, or it is paid on every turn |
| `transform_llm_output` | replaces the final assistant text | terseness post-processing, risky |

`ctx.register_system_prompt_section()` freezes text at session start; it saves
nothing over a marker-gated `pre_llm_call` injection and adds a wrapper.

## Rules that decide whether the plugin survives

1. **Fail open.** Catch everything, return `None` on doubt. A plugin must never
   be the reason a tool result is missing.
2. **Never register a tool to save tokens.** A schema rides every request
   forever; expose reporting as `ctx.register_command("name", fn)` instead.
3. **Never append text to a JSON tool result.** Tool results are JSON far more
   often than not, and trailing text breaks every downstream `json.loads`. Put
   the note in a dedicated key (`_saver`) and re-dump.
4. **A wrapper is not the payload.** `read_file` returns
   `{success,path,content,total_lines,file_size,...}`; `search_files` returns
   `{total_count,matches_format,matches_text,complete}`. Summarising a wrapper
   as "an object with 8 keys" deletes the file the model asked for — handle the
   payload field or decline, never fall through to the generic JSON path.
5. **Detect by evidence, not vibes.** A README saying "3 failed" is not a test
   report; a `search_files` dump of `def` is not a log. Require a real marker
   line before choosing a lossy pass.

## Config

`config_keys` and `config_schema` entries must be **dotted, two levels or more**
(`compress.enabled`), or the manifest silently drops them with
`must be a dotted path at least two levels deep`. Read them with
`ctx.get_config("compress.enabled", True)` — the call itself accepts one level,
the manifest does not.

## Validate, reload, test

```bash
hermes plugins validate ~/.hermes/plugins/<name>
hermes plugins disable <name> && sleep 1 && hermes plugins enable <name>
```

There is **no `hermes plugins reload`** in this build; an enable/disable cycle is
what re-discovers and reloads modules in the running gateway. A code change is
not live until that cycle runs.

Tests: `python -m unittest discover -s tests`. Benchmarks: run the engine over a
corpus of **real** captures (`scripts/corpus.sh` style) and print per-file
ratios; decline counts as a first-class outcome, so never report the average of
only the wins.

## Verifying it actually fires

Unit tests do not prove the hook is registered. After enabling, make one real
tool call whose output exceeds the size floor and look for the footer/note in
what returns. That is the only honest end-to-end check.
