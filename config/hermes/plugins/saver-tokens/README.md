# saver-tokens

Deterministic compaction for tool output. It cuts what the model reads at the
seam where the bytes enter context, and leaves a note saying exactly what it
did and where the original is.

```
[saver-tokens: log · 27.2K→8.4K B (-69.2%) · est 7,777→2,402 tok · full: /home/u/.hermes/cache/saver-tokens/1796440715-1781-log.txt]
```

That path always exists. When the copy cannot be written, the note says so and
says how to recover instead of pointing at nothing.

## Why this exists

`caveman-shrink` (retired now that this plugin covers its seam) proved the idea
on one seam (`transform_terminal_output`). It
leaves most of a session's bill untouched: `search_files`, `read_file`,
`execute_code`, connectors and every MCP tool go through
`transform_tool_result`, which nothing was watching. `saver-tokens` covers both
seams with one engine, writes the JSON-safe note that a `json.loads` consumer
can still parse, keeps a ledger you can audit, and adds the rule block that
stops the waste at the source instead of cleaning up after it.

## Two seams, one engine

| Hook | Fires | Why it matters |
|---|---|---|
| `transform_tool_result` | after every tool call, before the result enters context | the only place that sees `search_files`, `read_file`, MCP and connector output |
| `transform_terminal_output` | after a bounded foreground capture and on `process_manage` polls | background jobs never reach the tool hook |
| `pre_llm_call` | once per session, when the rule block is missing from the transcript | the source-side lever: cheaper tool shapes, no pasted payloads |

The rule block is injected **once per session**, not once per turn. A per-turn
injection would be re-read on every API call for the rest of the conversation —
that is a cost, not a saving. If compaction drops the block, the next turn puts
it back.

It registers **no tools**. A tool schema rides every request forever, so a
"savings" plugin that adds one pays a permanent tax to save a temporary one.
Reporting is `/saver`, which costs nothing until you type it.

## Measured, not promised

Run `python scripts/bench.py <corpus-dir>` to reproduce. Corpora built from
this machine (Arch, `journalctl`, a real repo diff, a real 300-match search):

**Mixed coding session** — the honest mix, including everything it refuses:

| payload | shape | before | after | saved |
|---|---|---|---|---|
| `journalctl -n 800` | log | 100,205 | 8,908 | 91.1% |
| `systemctl list-units --all` | table | 72,570 | 3,360 | 95.4% |
| `search_files` 300 matches | matches | 17,571 | 9,550 | 45.6% |
| `read_file` JSON, 400 lines | json | 1,808 | 370 | 79.5% |
| `read_file` Python source | — | 21,747 | 21,747 | declined |
| `web_extract` markdown doc | — | 12,000 | 12,000 | declined |
| `pacman -Q` | — | 15,502 | 15,502 | declined |
| `git diff` (context-heavy) | — | 11,172 | 11,172 | declined |
| unittest run under the floor | — | 1,145 | 1,145 | declined |
| **total** | | **253,720** | **83,800** | **67.0%** |

**Raw payload corpus** — 1.1 MB of logs, diffs, `find`, `grep -rn`, `du`:
**91.5%** saved overall (97.8% and 98.3% on two journal dumps, 94.0% on `du`,
69.8% on `find`, 56.5% on `git log -p`, 39.1% on a search envelope).

**Live ledger after the first two tool calls of a real session**: 46.0 KB →
18.1 KB, **60.8%**.

Scope, stated plainly: these numbers are **tool-output** tokens, which is the
part a plugin can touch. The system prompt, tool schemas, skills and the
conversation itself are not compressed — the rule block attacks their growth
(cheaper tool shapes, no pasted bodies, terse replies) but the ledger cannot
measure that, and this README will not pretend it does.

## What it recognises

| Shape | Kept | Loss |
|---|---|---|
| JSON / JSON Lines | count, key list, constant fields, head+tail sample | rows beyond the sample |
| Logs | severity lines, tracebacks, failures, ±2 context, repeats as `(xN)` | non-decisive lines |
| Test output | `FAILED`/`ERROR` rows, assertion detail, the `N passed, M failed` line | progress rows |
| Unified diff | every `+`/`-` line, hunk headers, commit headers | context beyond 1 line per side |
| `search_files` rows | every row, path prefix emitted once | rows past the byte ceiling, announced |
| Path lists (`find`, `grep -rn`) | every path, prefix emitted once | nothing, if it fits |
| Size lists (`du`) | largest 60 entries | the tail |
| systemd tables | header, state tally, non-boring rows | `active running/exited/mounted` rows |
| Anything with ANSI, `\r` progress frames, repeated runs | de-noised text | nothing |
| **Source code, prose, YAML/TOML, package lists, error results** | **untouched** | **—** |

A document, a source listing or an error result is the payload. Summarising it
is data loss with extra steps, so the engine refuses before it tries.

## Rules it obeys

1. **Payload is verbatim.** Error lines, tracebacks, paths, counts, test
   summaries, every `+`/`-` of a diff and every JSON key are copied character
   for character. A sampler that rounds a number is worse than no sampler.
2. **Fail open.** Unknown shape, ambiguous evidence, thin win (keeping more than
   70%), or any exception ships the original bytes. The plugin is never the
   reason a result is missing.
3. **A wrapper is never mistaken for the payload.** Tool results are JSON
   envelopes; collapsing one to "an object with 8 keys" deletes the file the
   model asked for. Envelopes get the payload-field pass or nothing.
4. **The note is honest.** A path in the note is a file on disk. If the copy
   fails, the note says the text was not saved and how to get it.
5. **The note never breaks JSON.** On an envelope it rides a `_saver` key; on
   bare text it is a trailing line.
6. **No double work.** Both seams check the result for the stamp, so a terminal
   result that already passed the tool hook is not compressed twice.

## Install

```bash
ln -s ~/.dotfiles/config/hermes/plugins/saver-tokens ~/.hermes/plugins/saver-tokens
hermes plugins enable saver-tokens        # reloads the running gateway
hermes plugins disable saver-tokens       # off, keeps the files
python -m unittest discover -s tests      # 31 tests
hermes plugins validate ~/.hermes/plugins/saver-tokens
```

Settings, under `plugins.entries.saver-tokens.settings`:

| key | default | meaning |
|---|---|---|
| `compress.enabled` | `true` | master switch for both seams |
| `compress.spill` | `true` | write the original of any compaction ≥ 8 KB to `~/.hermes/cache/saver-tokens/` |
| `rules.enabled` | `true` | inject the once-per-session cost-discipline block |

## `/saver`

```
saver-tokens — last 24h
compressions: 2
tool output:  46.0K -> 18.1K bytes  (saved 28.0K, 60.8%)
estimated:    ~11,509 -> ~4,513 tokens  (at ~3.5 bytes/token)

by shape:
  log                       1x     27.2K -> 8.4K     69.2%
  search_files:matches      1x     18.8K -> 9.7K     48.6%
```

`/saver session` (default, last 24 h), `/saver week`, `/saver all`.

## Recover the full text

Every note names a spill file. Read it with `read_file` (it is data, so the
engine will compact it again — pass `offset`/`limit` and read the slice you
need), or re-run the original command narrower. The engine has no opinion about
which is cheaper for you; it just refuses to make the choice invisible.

## Known limits

- Token counts are estimated at ~3.5 bytes/token. The **savings ratio is byte
  exact**; only the absolute token figure is an estimate.
- One compaction is one result: a 60% cut on a 30 KB log removes 18 KB once,
  which then stops being re-read on every later API call in that session. The
  ledger counts the first, not the compounding.
- Path-prefix elision is lossless; row withholding is not, and it is always
  announced on the first line of the block.
