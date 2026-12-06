# Plaque checks

One harness for `config/quickshell/<panel>`, run once per panel. It exists
because two things about a plaque cannot be judged by reading QML: whether its
entrance is a fade *and* a lift (the first pass shipped the fade alone and called
it done), and whether the key hints in its footer actually fit the plaque.

```
./run-all.sh          # every panel, exits non-zero on any failure
./fit-all.sh          # every panel at every compositor scale, ditto
./fit-launcher.sh     # the launcher at every scale: needs the session
./power-behavior.sh   # the power menu's list, cursor and key map, offscreen
./capture-all.sh DIR  # one grab per plaque, for eyeballing
```

| Harness | What it proves | How |
|---|---|---|
| `entrance-test.qml` | The plaque starts transparent at `motionEntranceOffset`, decelerates, lands on zero over `motionEntranceDuration`, and `mapToItem` puts the paint back on the anchor with it. Every `LegendRow` in the plaque fits the width its row was given. | `quickshell -p` with the real panel inside a window, offscreen |
| `fit-test.qml` | The plaque fits the frame its shell hands it at a given compositor scale (`availableWidth`/`availableHeight`), and every stack that was clamped owns a scroller taller than its height. | Same, with `VW`/`VH`/`TAG` in the environment and the viewport injected the way the shell does |
| `fit-launcher.sh` | The launcher fits its frame and its app grid ends on a whole row at every scale. | Live, not offscreen: the launcher is a shell config inside a `PanelWindow`, and the offscreen platform has no layer-shell backend to build one. Its `LAUNCHER_FIT=VWxVH` probe forces the frame, prints one line and quits |
| `power-behavior.qml` | The power menu holds exactly three ends in least-to-most-destructive order, hibernation is absent, every row raises its own signal alone, the cursor wraps both ways, the key map (`↑`/`↓`/tab/enter/escape) does what the footer promises, an unrelated key is not consumed, and an out-of-range row does nothing. | `quickshell -p` offscreen over the plaque, whose rows only raise signals — the run ends no session |

## Why the frame is injected and not read

A plaque's size used to come from its tokens alone. A compositor scale shrinks
the *logical* screen (1920x1080 at 1.75x is 1097x617), so at 1.75x and up a
plaque sized by tokens ran off the edge — the task board was 1240 px wide on a
1097 px screen. Each panel now takes `availableWidth`/`availableHeight` (0 =
unmeasured, the token sizes stand) and clamps to it: the board re-cuts its four
lanes, the vertical stacks scroll, and `clip: true` means nothing the frame cuts
away is painted outside the plaque. The shells pass their own `window.width` /
`window.height`; the harnesses pass the number under test. Nothing reads `parent`,
so a preview or a test cannot change the size the desktop draws.

## Two traps

- **The harness runs without services.** A panel that binds to a singleton
  (`NetworkState.status`, `MonitorState.status`) sees `undefined` here, so its
  footer falls back to a message branch and the legend does not paint. The
  layout asserts still hold — the row is laid out, only hidden — but the *pixels*
  of those two footers have to be checked live. `run-all.sh` therefore treats
  `TypeError` as expected noise and fails only on hard QML errors.
- **`mapToItem` is the contract, not the token.** Asserting `entranceLift`
  alone would pass a transform that is declared and never applied. Measured
  against a real grab on 2026-11-23: the plaque's top gilt row sits at 40 px at
  rest and 48 px while held at the offset, which is why the harness asserts the
  mapped edge too.

The launcher's plaque lives inside its `shell.qml`, so it needs a PanelWindow
backend to instantiate at all: `entrance-test.qml` cannot reach it, so the
entrance is checked live, and the fit gate runs it whole (see `fit-launcher.sh`).
