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

## Making a plugin speak as the user

There is **no public seam for prefilling the composer** (a draft without sending). The only
supported way to put words in the user's mouth is `ctx.inject_message(text, role="user")`,
which queues the text as that session's next turn and drains it when the session is idle.

- Requires `plugins.entries.<plugin-id>.allow_gateway_injection: true` — at the **entry**
  level, not under `settings` (`_plugin_settings_entry` returns the whole entry). With it
  missing, `inject_message` returns `False` and logs why; print the rewrite as a fallback.
- Call it keyless first (the host resolves the calling session); fall back to
  `hermes_cli.plugin_session.session_key()` when the TUI host rejects the key. That import is
  private — the validator will flag it, which is acceptable inside a `try/except` fallback.
- Bare `python -m unittest discover` passes silently if the file uses its own runner:
  run `python tests/test_<name>.py` and read its summary.

## Patching plugin code: two traps

1. **The secret redactor eats `param=<identifier>`.** Writing
   `ctx.inject_message(text, session_key=key)` into a patch or heredoc lands as
   `session_key=***` and the file no longer parses. Pass a kwargs dict instead:
   `ctx.inject_message(text, **{"role": "user", "session_key": session})`.
2. **Only commands reload hot.** After `hermes plugins disable/enable`, the gateway reports
   `active in the running gateway now: gateway_commands; deferred: tools (next session)` — so
   `/commands` are testable immediately, a new tool is not.

## Verify the rewrite before letting the plugin submit it

A rewrite destined to be *sent* may not carry open questions. Give that door its own system
prompt that forbids `[TODO]`/`[assumption]` markers, then gate on `code_intact` and
`placeholders == 0`. Sharing the tool's system prompt (which is told to leave `[TODO]`s) with
a submit door creates a gate that can never pass — that is why the `llm_request` middleware
discarded every rewrite it ever paid for.

## Validate, reload, test

```bash
hermes plugins validate ~/.hermes/plugins/<name>
hermes plugins disable <name> && sleep 1 && hermes plugins enable <name>
```

There is **no `hermes plugins reload`** in this build; an enable/disable cycle is
what re-discovers and reloads modules in the running gateway. A code change is
not live until that cycle runs.

Tests: `python -m unittest discover -s tests`, but check how the file is
written first — a suite built of bare `def test_*` functions and a `__main__`
runner reports "Ran 0 tests" under unittest (that is a silent pass, not green).
For those run `python tests/test_<name>.py` and read its own summary line.
Benchmarks: run the engine over a
corpus of **real** captures (`scripts/corpus.sh` style) and print per-file
ratios; decline counts as a first-class outcome, so never report the average of
only the wins.

## Verifying it actually fires

Unit tests do not prove the hook is registered. After enabling, make one real
tool call whose output exceeds the size floor and look for the footer/note in
what returns. That is the only honest end-to-end check.
