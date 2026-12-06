# improve-prompt

A prompt is a task statement. Most of them arrive as a shrug — *"arregla eso que se ve
mal y agrega algo bonito"* — and the agent guesses, because guessing is what it has.
This plugin turns the shrug into something checkable: context, goal, the concrete task,
the optional instructions, the optional restrictions, and a closing output line that is
always the same — one fixed shape, six labelled blocks, always the same.

It does it **without being asked**: every user message goes through the middleware, and
only the ones the free pass calls vague are rewritten. There is no command to type and no
trigger to remember.

## What it does

Two cost levels, and the free one runs first:

1. **Deterministic analysis** (`analysis.py`, no model, no network). Counts words, detects
   intent, finds existing structure, flags vague terms, counts distinct asks, lists the
   blocks that are missing, and extracts every code payload. Verdicts: `skip:short`,
   `skip:question`, `skip:already-structured`, `rewrite`.
2. **One rewrite**, only when the verdict is `rewrite`: a single `ctx.llm.complete()` call
   on the plugin's own auxiliary task `improve_prompt`. No second "scoring" call — the
   analysis already knows what was missing, so it goes into the rewrite instruction.

The rewrite is not allowed to invent anything. Unknowns stay as `[TODO: ...]`; guesses
appear inline as `[assumption: ...]`. Output language follows the input. A rewrite that
still carries `[TODO]`s is never swapped in: the author's own words beat a form full of
open questions.

## Code is a payload, never prose

The model is told, in the system prompt and again next to the payload, that it rewrites
the **text** of the prompt only: every fenced block, inline snippet, command, HTML, YAML,
JSON, SQL and config line is reproduced byte for byte, indentation and typos included.

That is a promise, so it is checked instead of trusted. `analysis.code_preserved` extracts
every payload from the original — fenced (``` ``` ``` and `~~~`), inline (`` `x` ``) and
indented (four spaces or a tab) — and requires each one to appear in the rewrite exactly
as many times, byte for byte. If the rewrite reindented a snippet, renamed a flag, added a
semicolon or dropped a fence, the whole rewrite is discarded and the original message goes
through untouched. Silently "improving" code is the one failure this plugin refuses to
have.

## Three doors

| Door | Use |
|---|---|
| Command `/improve <text>` | You rewrite your own message. The text goes through the same cheap rewrite (submission voice: no `[TODO]` markers, code untouched) and is then submitted as your next turn via `ctx.inject_message` — as if you had typed it and pressed Enter. Always delivers: if the deterministic pass says the text is already clear, it goes out unchanged. |
| Tool `improve_prompt` | The agent calls it on a prompt it was handed: `{prompt, max_words, rewrite}`. Returns the analysis, the scaffold, the rewrite, and whether the code survived. Same fixed shape, no choice to make. |
| `llm_request` middleware | Automatic: right before every model request, the last user message is analysed and rewritten in place when it deserves it. Off by default (`auto.enabled`). Kept for the day it can satisfy its own gate — see below. |

A message that is short, a plain question, or already structured costs nothing and is left
exactly as written. So does a message whose rewrite fails, exceeds the character cap, or
edits code: the turn continues with the author's own words.

`/improve` needs `plugins.entries.improve-prompt.allow_gateway_injection: true`, because
submitting a turn is plugin injection. Without it the command prints the rewrite instead of
sending it.

## The echo is the client's, not the plugin's

Before the command runs, the Ink TUI already painted what you typed as a local `slash` row
(`appendMessage({ kind: 'slash', … })` in `src/app/useSubmission.ts`), so the raw prompt sits
on screen next to the rewrite. That row is never persisted and never reaches the model — in
`state.db` there is not one `user` row starting with `/improve`, only the injected rewrite.
It is cosmetic, and no plugin seam can delete it: see `docs/hermes-tui-slash-echo.md` for the
local source patch that drops the row for `improve` alone.

## Why the middleware is off

It asks the model for `[TODO]` markers when context is missing, then refuses any rewrite
that still carries one. A vague message is vague *because* context is missing, so the gate
could never pass: twelve consecutive runs, twelve discards, one paid call per message. The
command door has no such contradiction — it uses a system prompt that forbids markers and
sends the result, and it only runs when you ask.

## Settings

| Key | Default | Meaning |
|---|---|---|
| `auto.enabled` | `false` | The automatic pass. |
| `status.show` | `false` | Print the `enviado · chars · model · tok` line after `/improve`. Off by default: that line then only goes to the log. |
| `voice` | — | Removed in 0.4.0: there is one shape now. A leftover `voice:` in your config is ignored. |
| `max_words` | `220` | Word budget given to the model. |

Set them with `hermes plugins config improve-prompt` (or under
`plugins.entries.improve-prompt.settings`).

## The shape

One shape, no choices. Every rewrite produces the fixed six-label skeleton, each label on its
own line in square brackets, wording verbatim in Spanish even when the prompt is in another
language. Four labels are always written; the two marked optional are dropped whole when the
author gave no detail that fits them.

| Label | Meaning |
|---|---|
| `[Contexto]` | Role, background and base data of the scenario: what is needed to read the request correctly. |
| `[Objetivo]` | The final purpose or global goal of the interaction. |
| `[Tarea]` | The exact, concrete action to execute right now. |
| `[Instrucciones]` *(optional)* | Specific steps, method or process rules. |
| `[Restricciones]` *(optional)* | Limits, exclusions and negative conditions. |
| `[Salida]` | Always the same closing sentence: deliver only the final result, brief, no greetings or unsolicited explanation. Any format the author asked for is kept after it. |

An optional label with no matching material is dropped whole — no label, no placeholder. A
mandatory label with nothing behind it gets a single `—`, never invented content. Dropping a
label does not shift the order of the rest. `[Salida]` is fixed on purpose: asking a model to
paraphrase a sentence that never varies only adds a chance to drift.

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

## Why a command and not only an automatic pass

A trigger is a thing you forget — that was the argument for the automatic pass, and the
automatic pass is exactly what could not pass its own gate. The command keeps the useful
half of the idea: the deterministic pass is still the gate, so it is free, testable without
a network, and a message that is already clear costs nothing. What changes is who pays for
the rewrite: it is one call, on request, instead of one call per vague message that gets
thrown away.

## Files

```
plugin.yaml        manifest
__init__.py        registration, tool, middleware, rewrite call, code gate
analysis.py        deterministic pass: intent, structure, vague terms, asks, code, scaffold
tests/             35 tests, no network: python3 tests/test_improve_prompt.py
```
