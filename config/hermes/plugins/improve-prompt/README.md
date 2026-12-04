# improve-prompt

A prompt is a task statement. Most of them arrive as a shrug — *"arregla eso que se ve
mal y agrega algo bonito"* — and the agent guesses, because guessing is what it has.
This plugin turns the shrug into something checkable: task first, context, constraints,
output shape, and a criterion that decides whether the job is done.

## What it does

Two cost levels, and the free one runs first:

1. **Deterministic analysis** (`analysis.py`, no model, no network). Counts words, detects
   intent, finds existing structure, flags vague terms, counts distinct asks, and lists the
   blocks that are missing. Verdicts: `skip:short`, `skip:question`,
   `skip:already-structured`, `rewrite`.
2. **One rewrite**, only when the verdict is `rewrite`: a single `ctx.llm.complete()` call
   on the plugin's own auxiliary task `improve_prompt`. No second "scoring" call — the
   analysis already knows what was missing, so it goes into the rewrite instruction.

The rewrite is not allowed to invent anything. Unknowns stay as `[TODO: ...]`; guesses
appear inline as `[assumption: ...]`. Code, paths, flags and quoted strings are copied
verbatim. Output language follows the input.

## Three doors

| Door | Use |
|---|---|
| Tool `improve_prompt` | The agent calls it on a prompt it was handed: `{prompt, voice, max_words, rewrite}` |
| Command `/improve <prompt>` | You paste a draft and get the rewritten prompt back |
| `/improve --raw <prompt>` | Analysis + scaffold only, zero model calls |
| `llm_request` middleware | Optional, off by default: a message starting with `!!` is rewritten **in place** before the model sees it |

The in-place rewrite only fires when the rewrite is actually usable. If the result still carries
`[TODO]` markers — the original was too vague to structure without inventing facts — the plugin
keeps your **original wording**, drops the `!!`, and lets the agent ask the questions. Replacing a
vague request with a form is worse than the vague request: the agent answers the form.

Voices: `structured` (Goal / Context / Constraints / Output / Done when), `concise`
(under 60 words, no headings), `detailed` (adds Plan and Risks).

## Cost

- Skipped prompts cost nothing: no call is made for short messages, plain questions, or
  prompts that already carry structure and no vague terms.
- Repeated identical prompts are served from an in-process cache (32 entries).
- Inputs over 12,000 characters are refused — improve the task statement, not the
  transcript.
- The route lives in `auxiliary.improve_prompt`. Default here is
  `opencode-go / glm-5.3-flash` (the cheapest paid route on this machine). For literally
  zero cost, pin a free model:

```yaml
auxiliary:
  improve_prompt:
    provider: opencode-go
    model: beam-free
```

## Settings

| Key | Default | Meaning |
|---|---|---|
| `auto.enabled` | `false` | Turn on the `!!` in-place rewrite (enabled on this machine) |
| `auto.trigger` | `!!` | Prefix that marks a message for rewriting |
| `voice` | `structured` | Shape used by the command and the middleware |
| `max_words` | `220` | Word budget given to the model |

Set them with `hermes plugins config improve-prompt` (or under
`plugins.entries.improve-prompt.settings`).

## Why not rewrite every message

Because it doubles the cost of a conversation and silently edits the user's words. The
middleware exists for the case where you want it, behind an explicit trigger you typed.
Nothing fires on a message you wrote normally.

## Files

```
plugin.yaml        manifest
__init__.py        registration, tool, command, middleware, rewrite call
analysis.py        deterministic pass: intent, structure, vague terms, asks, scaffold
tests/             18 tests, no network: python3 tests/test_improve_prompt.py
```
