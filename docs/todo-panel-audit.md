# Todo panel — state and error audit

Run with `ui_state_and_rendering_defect_audit`, `error_path_and_exception_audit` and
`boundary_and_contract_mismatch_audit` after the panel started feeling wrong in use.
Every finding below was driven on the running surface (`qs ipc -c todo call …`) with a
fault injected into the data layer, not read off the source.

## State list

| State | Where | Verdict |
|---|---|---|
| loading (first read, 0.12 s) | `tasks = []` until the first line | driven — shows `Nothing open` for one read; with the read at 0.12 s this is a flash, not a lie |
| empty (board has no open card) | empty line | driven |
| error, read (board unreadable) | `ingest()` → `readError` | driven — was `Nothing open`; now the header carries the reason and the list stays |
| error, write refused | `onExited` → `actionError` | driven — was invisible; now one line for ten seconds |
| stale / mid-write | `ingest()` merge over `writing` | driven — was a flicker; now the optimistic card holds |
| pending write | placeholder id + `saving` | driven |
| more rows than fit (4) | clipped window + cursor offset | driven with five fixtures |
| long, emoji, RTL titles | `elide` + id column | driven — ellipsis, id and pill all survive; Arabic truncates on its logical end |
| refused while another write is in flight | CLEAR | reasoned (bound) |

Driven: 8. Reasoned: 1.

## Findings fixed

| Sev | Location | Defect | Trigger | Repro | Fix |
|---|---|---|---|---|---|
| S2 +reach | `config/quickshell/todo/shell.qml:ingest` | a read landing during a write replaced the optimistic card, so the row went back to Todo and returned seconds later | a tick, then any poll or refresh inside the CLI's four seconds | `toggleCurrent` then `refresh` 0.7 s later: `open 1 done 4` with `writing=[id]` | keep the local version for the ids in `writing`, and append placeholders the board does not have yet |
| S2 +reach | `shell.qml:ingest` | a failed read rendered exactly like an empty board, and wiped the list that was on screen | board unreadable (`HERMES_KANBAN_DB` at an unreadable file / read-only sidecar) | panel showed 0 tasks and `Nothing open`; only the log said why | a failed read keeps the list and sets `readError`; the header shows it |
| S2 +reach | `shell.qml:onExited` | a refused write was invisible: the row reverted and nothing said so, which reads as "the click did not register" | any refusal (read-only board, a card that already changed) | `toggleCurrent` against a read-only board: the row came back, no message | the helper prints the reason on stderr, the panel shows it for ten seconds |
| S3 +reach | `shell.qml` | the action's own successful re-read cleared the message in the same second it was set | any refusal | `actionError` set and then emptied by the next `ingest` | two errors with two lifetimes: `readError` cleared by a good read, `actionError` by its timer |
| S3 +reach | `scripts/session/kanban-feed.py:main` | the CLI's paragraph-long refusal was pasted into a one-line card | any refusal | header elided mid-sentence | `human_error()` translates the two recurring shapes and caps the rest at 64 characters |

## Findings left open

| Sev | Location | Defect | Trigger | Fix |
|---|---|---|---|---|
| S4 +latent | `config/quickshell/todo/TodoList.qml:Column` | no virtualization: every card builds a delegate, four are visible | a board with hundreds of cards | window the `Repeater` around the cursor |
| S4 | `config/quickshell/todo/TodoList.qml:WheelHandler` | the wheel moves the cursor, so at either end of the list it does nothing | pointer at the first or last row | let the wheel move the window, or clamp with a bounce |
| S4 | `config/quickshell/todo/shell.qml:hitTest` | a debug affordance left on the production IPC surface | — | drop it, or gate it behind a probe flag |

## Boundary check

`kanban-feed.py` (producer) against `shell.qml` (consumer), field by field: `id`
string, `title` string (null becomes `(untitled)`), `status` string (anything but
`done`/`archived` is open, which is what the panel wants), `priority` int (null
becomes 0), `category` int (0 draws no pill, out of range draws none), plus `error`
(null on success). The new `stderr` line is additive: stdout keeps its shape, so a
consumer that never reads stderr is unaffected.

One trap found on the way, outside the panel: chmod'ing a SQLite file back to
writable does not make it writable again if the `-shm` sidecar is still read-only —
that is what kept saying "not writable" after the permission was restored.
