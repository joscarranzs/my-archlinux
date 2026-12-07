# The `/improve` command echo

`/improve <texto>` used to leave the raw prompt on screen, right above the rewrite it
delivers. This is where that row comes from and how this machine removes it.

## Where it is painted

Not in the plugin, and not in the session history. The Ink TUI appends the typed command as a
local row before it dispatches anything:

```ts
// ~/.hermes/hermes-agent/ui-tui/src/app/useSubmission.ts
if (looksLikeSlashCommand(full)) {
  const slash = prepareSlashSubmission(full, submissionTokens)
  appendMessage({ kind: 'slash', role: 'system', text: slash.display })
```

`prepareSlashSubmission` returns the input verbatim, so the row carries the whole command.
It is client state only: `select count(*) from messages where role='user' and
content like '/improve%'` on `~/.hermes/state.db` returns **0** — the model only ever sees the
injected rewrite, so the echo costs no tokens. It is a cosmetic duplicate, and every plugin
seam (`inject_message`, `transform_llm_output`, the `llm_request` middleware) sits downstream
of it.

## The patch

`scripts/hermes/tui-patch.py` hoists the parse, wraps the call in a guard for `improve` only,
and leaves every other slash untouched:

```ts
const parsed = parseSlashCommand(full)

// `/improve` rewrites the draft into its own message, so echoing the
// command line would print the same words twice in the transcript.
if (parsed.name !== 'improve') {
  appendMessage({ kind: 'slash', role: 'system', text: slash.display })
}
```

Every other slash (`/model`, `/plugins`, `/compress`) keeps its echo byte for byte. The
replacement is one anchor instead of two: with a second anchored edit the tree could end up
half-patched when upstream drifts, and the guard reuses the parse that already happened two
lines below, so the anchor has to span both.

Target the **source**, never `ui-tui/dist/entry.js`: the launcher compares source and bundle
timestamps and rebuilds the bundle when the sources are newer, which silently reverted a
dist-only patch. Patching the source means the build carries the guard into the bundle, and
the rebuilt `dist` ends up newer than `src`, so the next launches do not rebuild again.

## Staying applied

`hermes update` replaces the whole `~/.hermes/hermes-agent` tree, taking the patch with it.
The `~/.local/bin/hermes` wrapper therefore runs the patcher before `exec`:

```sh
"$HOME/.dotfiles/scripts/hermes/tui-patch.py" 2>/dev/null
exec /home/joscarranzs/.hermes/hermes-agent/.hermes/bin/hermes "$@"
```

It is idempotent (already patched → no-op, a few milliseconds) and fail-open: if the source no
longer contains exactly one known echo site, it prints why on stderr and leaves the tree
untouched — a stale echo is not worth a broken TUI. The pre-patch copy is kept once as
`useSubmission.ts.pre-echo-patch`.

```sh
scripts/hermes/tui-patch.py --check     # patched | unpatched
scripts/hermes/tui-patch.py --revert    # restore the backup, then relaunch
```

## Verification

- `node --check` on the rebuilt bundle passes; the guard appears exactly once in
  `dist/entry.js`.
- A probe launch of the TUI (pty, 25 s) renders with zero `ReferenceError`/`SyntaxError`.
- The wrapper is a no-op when the patch is already in place.

A live `/improve` after one TUI restart is the end-to-end check: only the rewrite should
remain. Relaunching is required because the running process holds the previous bundle in
memory.

## The automatic door

`/improve` on demand was still typing. The same script now also patches the submit path
(`auto-improve`, same file): a draft of four words or more that is not an acknowledgement
("sí", "no, dale", "ok gracias") is submitted as `/improve <draft>`. The plugin then decides
how much to touch — spelling, accents and punctuation only up to ten words; full polish
beyond — and delivers the result as the next turn, so with the echo gone the transcript shows
the rewrite once and never the raw draft.

The filter is the cost control: every wrapped message pays one `glm-5.3-flash` call, so short
replies ("dale", "sí"), commands and big pastes stay free. The group applies all-or-nothing —
half of it would leave the client calling an undefined function.

The wrap is opt-in by environment: `~/.local/bin/hermes` exports `HERMES_AUTO_IMPROVE=1` before
`exec`, and without it the client submits the draft untouched. That is not a feature flag for
taste — the vendored suite drives `dispatchSubmission` and asserts the text it sends, so
wrapping unconditionally failed ten of its tests in four files. With the gate, `npx vitest run`
is 2097/2097 and the behaviour on a real launch is unchanged.

