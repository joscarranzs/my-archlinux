# improve-prompt

A prompt is a task statement. Most of them arrive as a shrug — *"arregla eso que se ve
mal y agrega algo bonito"* — and the agent guesses, because guessing is what it has.
This plugin turns the shrug into something checkable: task first, context, constraints,
output shape, and a criterion that decides whether the job is done.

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

## You can read the rewrite too

A rewrite only touches the model's copy of your message, so without help you would never see
it. `ctx.post_message` fixes that: when a rewrite happens, the plugin posts it into the chat
as its own block, fenced with one backtick more than the longest run inside, so a snippet in
the prompt cannot close the block early.

Two labels, never both:

* **the model received this instead of your message** — the swap happened; what is shown is
  byte for byte what the agent read, plus the model and token count.
* **your wording went through untouched: the rewrite left N open question(s)** — the rewrite
  was paid for and declined, and the block shows what it wanted to send. That is how you find
  out the plugin is asking you for the context it could not invent.

`auto.show: false` silences the notice. The `improve_prompt` tool takes `show: true` for the
same effect on demand. A failed post costs nothing: the swap stands either way, and the log
says why it was not shown.

## Two doors

| Door | Use |
|---|---|
| `llm_request` middleware | Automatic: right before every model request, the last user message is analysed and rewritten in place when it deserves it. On by default; `auto.enabled: false` is the kill switch. |
| Tool `improve_prompt` | The agent calls it on a prompt it was handed: `{prompt, voice, max_words, rewrite}`. Returns the analysis, the scaffold, the rewrite, and whether the code survived. |

A message that is short, a plain question, or already structured costs nothing and is left
exactly as written. So does a message whose rewrite fails, exceeds the character cap, or
edits code: the turn continues with the author's own words.

## Settings

| Key | Default | Meaning |
|---|---|---|
| `auto.enabled` | `true` | The automatic pass. False disables it entirely. |
| `auto.show` | `true` | Post the rewrite (or the reason it was kept) into the chat. |
| `voice` | `structured` | Shape used by the rewrite: `structured`, `concise` or `detailed`. |
| `max_words` | `220` | Word budget given to the model. |

Set them with `hermes plugins config improve-prompt` (or under
`plugins.entries.improve-prompt.settings`).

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

## Why there is no trigger

A trigger is a thing you forget, and a rewrite that only happens when you remember to ask
for it is a rewrite that does not happen. The deterministic pass is the real gate: it is
free, it is testable without a network, and it is what keeps an automatic pass from
doubling the cost of every conversation. `auto.enabled` exists for the day you want the
agent to read your words raw.

## Files

```
plugin.yaml        manifest
__init__.py        registration, tool, middleware, rewrite call, code gate
analysis.py        deterministic pass: intent, structure, vague terms, asks, code, scaffold
tests/             43 tests, no network: python3 tests/test_improve_prompt.py
```
