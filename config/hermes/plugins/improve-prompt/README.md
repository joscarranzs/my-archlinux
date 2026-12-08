# improve-prompt

A prompt is a task statement. Most of them arrive as a shrug — *"arregla eso que se ve mal y
agrega algo bonito"* — and the agent has to read through the typos and the broken sentences
first. This plugin rewrites the message as a new piece of writing: **the same content, in the
author's own language, built in the order the work needs** — never a corrected copy of their
sentence-by-sentence layout — with every fact, name, number, path and code payload untouched.

Two strengths, four registers:

- **`rewrite`** (default) — writes the prompt again from scratch: its own order, its own
  sentences, natural prose. It does not mirror the author's paragraphs, list shape or
  connectors, and does not add a requirement they did not write.
- **`polish`** — the old pass: grammar, spelling, accents and punctuation in place, same
  structure and word order.

- **`humano`** (default) — natural, contemporary, human. The way a sharp colleague explains the
  task out loud, cleaned up: no corporate filler, no AI tics, no template opening.
- **`estandar`** — neutral, current, professional. No slang, no bureaucratic padding.
- **`formal`** — complete sentences, no contractions or colloquialisms, sober and precise.
- **`informal`** — close and conversational, short sentences, direct address only if the
  author used it.

## What it does

Two cost levels, and the free one runs first:

1. **Deterministic analysis** (`analysis.py`, no model, no network). Counts words, detects
   intent, finds existing structure, flags vague terms, counts distinct asks, extracts every
   code payload. Verdicts: `skip:short`, `skip:question`, `skip:already-structured`, `rewrite`.
2. **One rewrite**, only when asked for (the command and the tool force it) or when the
   verdict is `rewrite`: a single `ctx.llm.complete()` call on the plugin's own auxiliary task
   `improve_prompt`. No second "scoring" call.

The rewrite may not invent. A missing detail stays missing: no placeholders, no `[TODO]`, no
questions of its own, and any rewrite that carries one is never swapped in.

## Code is a payload, never prose

The model is told, in the system prompt and again next to the payload, that it rewrites the
**prose** only: every fenced block, inline snippet, command, HTML, YAML, JSON, SQL and config
line comes back byte for byte, indentation and typos included.

That is a promise, so it is checked instead of trusted. `analysis.code_preserved` extracts
every payload from the original — fenced, inline and indented (four spaces or a tab) — and
requires each one to appear in the rewrite exactly as many times. A reindented snippet, a
renamed flag or a dropped fence discards the whole rewrite and the author's text goes through.

## Three doors

| Door | Use |
|---|---|
| Command `/improve [tono] <texto>` | You rewrite your own message: `/improve formal arregla el slider que no sube`. The register word is optional (`humano` by default) and `--polish` / `--rewrite` override the strength for one call. The result is submitted as your next turn via `ctx.inject_message`, as if you had typed it and pressed Enter. Always delivers: when no model call is needed the text goes out unchanged. |
| Tool `improve_prompt` | The agent calls it on a prompt it was handed: `{prompt, tone, mode, max_words, rewrite}`. Returns the analysis, the text and whether the code survived. |
| `llm_request` middleware | Automatic: right before every model request, the last user message is analysed and rewritten in place when it deserves it. On by default; `/autoimprove off` turns it off. |

A message that is short (≤10 words), a plain question, or already structured costs nothing and
is left exactly as written. So does a message whose rewrite fails, exceeds the character cap,
or edits code: the turn continues with the author's own words.

`/improve` needs `plugins.entries.improve-prompt.allow_gateway_injection: true`, because
submitting a turn is plugin injection. Without it the command prints the rewrite instead of
sending it.

## The echo is the client's, not the plugin's

Before the command runs, the TUI already painted what you typed as a local `slash` row, so the
raw prompt sits on screen next to the rewrite. That row is never persisted and never reaches
the model — in `state.db` there is not one `user` row starting with `/improve`, only the
injected rewrite. It is cosmetic, and no plugin seam can delete it: see
`docs/hermes-tui-slash-echo.md` for the local source patch that drops the row for `improve`
alone.

## Settings

| Key | Default | Meaning |
|---|---|---|
| `auto.enabled` | `true` | The automatic pass. `/autoimprove off` leaves only the command. |
| `tone.default` | `humano` | Register when a door does not name one: `humano` · `estandar` · `formal` · `informal`. |
| `mode.default` | `rewrite` | Strength: `rewrite` reorganises, `polish` only corrects in place. |
| `status.show` | `false` | Print the `enviado · chars · tono/modo · model · tok` line after `/improve`. Off: the line only goes to the log. |
| `rewrite.max_words` | `220` | Word budget given to the model. The ceiling tracks the original length; the flat `max_words` key still works. |

Set them with `hermes plugins config improve-prompt` (or under
`plugins.entries.improve-prompt.settings`).

## Cost

- Skipped prompts cost nothing: no call for short messages, plain questions, or prompts that
  already carry structure and no vague terms.
- Repeated identical prompts are served from an in-process cache (32 entries), keyed by
  strength and register: the same text rewritten as `formal` is a second, paid product.
- Inputs over 12,000 characters are refused — improve the task statement, not the transcript.
- The route lives in `auxiliary.improve_prompt`. Default here is `opencode-go /
  claude-haiku-5-5`: at $0.1/$0.5 per million tokens it costs the same as GLM-5.3-Flash and
  rewrites as prose instead of patching the original. For literally zero cost, pin a free
  model:

```yaml
auxiliary:
  improve_prompt:
    provider: opencode-go
    model: subq-savant-1.4-free
```

## Files

```
plugin.yaml        manifest
__init__.py        registration, tool, middleware, rewrite call, registers, code gate
analysis.py        deterministic pass: intent, structure, vague terms, asks, code
tests/             59 tests, no network: python3 tests/test_improve_prompt.py
```
