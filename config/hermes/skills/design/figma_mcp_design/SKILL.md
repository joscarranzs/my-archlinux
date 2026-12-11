---
name: figma_mcp_design
description: Use when designing in Figma through the MCP server.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Figma, MCP, Design, Tokens, Pages]
    category: design
    requires_toolsets: [terminal, file]
---

# Figma MCP design work

Authoring in a real Figma file through the Figma MCP server: connect, discover the existing
file, build tokens, compose specimen sheets and screens, and prove each step with a screenshot.
The server exposes ~54 tools; the ones that matter are `get_metadata`, `get_design_context`,
`use_figma` (the Plugin API), `get_screenshot`, `create_session`.

## When to Use

- "define esto en Figma", "crea las páginas", "pasa el tema a variables", "trabajemos el redesign"
- A Figma URL arrives and the deliverable lives in that file.
- Tokens must exist in Figma before screens (variables + text styles), or the reverse: reading
  an existing file's structure before touching it.

## Prerequisites

- Server configured: `hermes mcp list` shows `figma` with `auth: oauth`. The OAuth flow, the
  non-interactive `add` recipe and the cached-token layout are documented in the
  `hermes-agent` skill's native-MCP reference.
- Cached credentials at `$HERMES_HOME/mcp-tokens/figma{,.client,.meta}.json`. If absent, the
  user must run `hermes mcp add figma --url https://mcp.figma.com/mcp --auth oauth` in a real
  TTY and paste the redirect back — never guess or type credentials yourself.
- The Figma file URL (`https://figma.com/design/<fileKey>/...`); the fileKey is the 22+ char
  segment after `/design/`.

## Tools when the registry has not caught up

MCP tools added mid-session are missing from the running session's tool registry. Do not stop
and do not tell the user the install failed: drive the server over raw JSON-RPC with the cached
bearer token using `scripts/figma_mcp.py` (import `FigmaMCP`, then `.call("use_figma", {...})`).
It handles `initialize` → `notifications/initialized` → `tools/call`, the `Mcp-Session-Id`
header, and SSE `data: {...}` framing.

Parse gotchas that cost time: `tools/call` returns `content[0]` = the JSON payload and
`content[1]` = a boilerplate instruction string — `json.loads` only element 0. `get_screenshot`
returns a hosted URL, not bytes: `curl -o file.png` it, then inspect with vision.

## Procedure

1. **Read the guidance the server ships, not just the tool schema.** Before the first
   `use_figma`, fetch the MCP resources `skill://figma/figma-use/SKILL.md` and
   `file://figma/docs/structure-figma-file.md` (`resources/read`), and pass
   `skillNames: "resource:figma-use"` on every `use_figma` call. They encode page-switch rules
   and the Plugin API invariants; skipping them is how the first three calls fail.
2. **`create_session` once**, then pass its `sessionId` on every file call. `get_metadata` with
   no `nodeId` lists the file's pages — do that before declaring a file empty or busy.
3. **Tokens before pixels.** Variables + text styles first (see
   `references/tokens-and-modes.md`), then a specimen sheet, then primitives, then screens.
   A redesign built on ad-hoc hexes cannot be re-themed and will be thrown away.
   Before designing any surface, **inventory the sheet — it is the spec, not a mood board**. Its
   top-level children are a `Section / X` label frame plus a content frame with the same name, and
   each content frame holds `Card / <Component>` frames whose `stage` (376 wide, placed at 23,23)
   is the working prototype: geometry, fills, fonts, caption. Dump the tree once with a signature
   function (`name/type/x/y/w/h`, `fills`, `strokes`, `cornerRadius`, `font+style+size+tracking`,
   recursing to depth 6) instead of pulling XML for a 10 000 px sheet, and read the `Metrics`
   collection before choosing a single number.
4. **Page architecture**: one page per surface, numbered `NN · Name` from `00`, and **no cover or
   Index page** — an index goes stale the first time a page is dropped, and this user deletes it on
   sight. A page exists only for a surface the file itself owns: bar, panels, launcher, lock screen,
   SDDM. The compositor's own desktop and third-party app UIs do not get one — Hyprland and the apps
   only take the palette, so redesigning them is out of scope. When the page list changes, delete and
   renumber in one call, then report the new list.   Create pages in one call (`figma.createPage()` needs no
   page switch), then populate them in later calls — one `setCurrentPageAsync` per call. **Resolve
   the target page by its name, never by its `NN ·` prefix**: `p.name.startsWith('04 ·')` lands on
   whatever currently holds number 04, and building the top bar there mixed two deliverables on the
   Desktop page. Match the words (`startsWith('05 · Top Bar')`), switch, and `return
   figma.currentPage.name` so a wrong page shows up in the tool result before the work lands.
   Screen
   anatomy, layout × mode variants, the ruled section row and the pre-ship checklist live in
   `references/screen-composition.md`; copy-paste blocks for the section plan, the media module,
   the segmented gauge, brand marks and the **panel surface (paper card, light/dark pair, calendar
   grid), the control/list panel with its credential–connecting–error states, the feedback toast and
   a panel page's column map** are in `references/composition-recipes.md`.
5. **Compose, then verify.** After each mutating call, `get_screenshot` the node you built and
   look at it. Fix what the screenshot shows before adding the next section; a later section
   hides a broken earlier one.
6. **Close claims on evidence**: node IDs returned by the call, `get_metadata` re-read for
   structure, and a read-back of variable values compared against the source JSON.
7. **Audit alignment numerically before calling it done.** Dump `x/y/w/h` for every card and
   every screen child, assert the invariants in Python (row heights, grid columns, overflow,
   near-centre offsets, margin symmetry, vertical centres), fix what fails, re-dump. The checks,
   the fixes and the traps live in `references/layout-audit.md`; a screenshot at 1024 px cannot
   see a 1 px jitter or a 28 px margin error, and the user will.

## Craft rules that this user enforces

- **Fidelity to the reference beats invention.** When the ask is "replicate this UI", copy the
  actual construction (hairline rules under rows, ticks outside the circle, degree sign as a
  superscript, uppercase tracked micro-labels, one accent = ink). Do not substitute a generic
  "clean dashboard".
- **Design *in* the proposed language, not the incumbent UI.** Once the language exists (paper +
  ink, 1 px outlines, hairlines, uppercase tracked micro-labels, inverted active state), the
  surface has to be re-derived from those primitives. Porting today's layout — dots, window title,
  clock, icon tray — into the new palette is a recolour, and it reads as "estás replicando el
  design actual". Name in the reply which primitive each module comes from, so the derivation is
  auditable: numbered workspace cells with the active one inverted, micro label above each value,
  segmented scale instead of a bare number. Do not add an instrument the surface does not need: a
  minute ruler, tick arc or gauge invented to look technical reads as decoration and gets rejected
  as "no le veo forma ni coherencia".
- **Read the shipped implementation for behaviour, never for layout.** When the surface already
  exists in the dotfiles (a QML panel), open it for the feature inventory — what it lists, what it
  counts, which keys it binds — then design the composition from the sheet. Drawing the same grid
  of icons in paper and ink earns "es muy parecido al que ya tenemos, reinventa un concepto según
  foundations": a recolor of the incumbent is not a concept. The idea has to come out of the
  sheet's own paperwork (ruled index, label/value rows, hairlines, an inverted query block) and the
  reply should name it in one line — "índice con ficha", not "rejilla de apps".
- **Confirm what a named panel reports before drawing a pixel.** A bar panel's name is not its
  content: "AI" is a spend meter (provider credit plus the 5 h / weekly / monthly windows), not a
  chat; "task" was a 1 700-line kanban reduced to two tabs and four rows. Ask, or read the service
  the panel talks to, then draw. A plausible generic surface for the name costs a whole round.
- **Reinvention gets a proposal before pixels.** When the complaint is that the surface is
  replicating the incumbent ("está replicando el design actual"), write one direction before
  building: each module mapped to the primitive it derives from, the break with the old layout
  named ("no dots, no window title, no centred clock, no icon tray"), and the one geometry
  decision you would take with its reason ("40 px, porque un reloj de 20 necesita 10 de aire
  arriba y abajo"). One such proposal earns a go-ahead in a single round; variants earn a rejection.
- **Coherence before cleverness.** A strip rejected with "no le veo forma ni coherencia" means the
  zones were composed on three different vertical logics (stacked left, single-tier centre, stacked
  right) and the ornament carried nothing the surface had to say. Do not answer that with more
  detail — rebuild on one rule set: every cluster centred on the same `y`, one construction per
  module type, three type sizes at most, one accent, and the form carried by a 12-column grid with
  full-height rules instead of by decoration. Accept symmetric negative space; a full-looking strip
  is not a better strip. Prove it with the audit (`cy` of every cluster equals `H/2`).
- **Sections, not clusters.** When the user names the regions themselves ("el logo es una sección,
  workspace es otra, el reproductor otra"), each module becomes its own full-height ruled section
  instead of a floating cluster: width = content + 2 × pad, one pad for every section, a 1 px rule
  between sections, and any leftover width goes to the single elastic module (a progress track),
  never spread as uneven padding. Then a later addition ("añade cpu y ram", "pon fecha también")
  either takes its own section or joins the section it belongs to — the date shares the clock's
  section, it does not get a second one — and nothing already approved is re-flowed. When they
  then say "izquierda X, derecha Y" *inside* a section, pin each cluster to that section's inner
  pads (`section.x + PAD` and `section.right − PAD`) and let the middle stay empty; composing them
  adjacent and centring the pair reads as "están juntos" and gets sent back. Inside the right-hand
  cluster the related pair still sits tight (20 px), not a 40 px spread.
- **A bar module is a micro-layout, not a string.** "Muy plano y básico" / "tacanio con el detalle"
  means one value alone is not a module. Derive the internals from the Foundations primitives: a
  gauge is label + value + segmented meter, a player is cover tile + artist + title + 1 px track
  with a 2 px fill and 3 px head + mono timecode + playing marks. Height is the budget that buys
  the detail — 40 px holds one line, 56 holds a three-row player plus gauges — so raise it and say
  in the reply what the extra height bought.
- **Reach for the sheet's primitive before building one.** When a module has to show a level, the
  Foundations sheet already documents `Ring / track + arc` (track at 14 % ink, arc from 12 o'clock
  clockwise, value centred inside the ring) and `Progress / pill`. The user names the sheet when a
  module looks improvised, so reuse the construction verbatim and cite it in the reply ("anillo de
  28 px, pista al 14 %, valor dentro") instead of inventing a sparkline or meter the sheet does not
  have. A module built from type alone reads "muy plano".
- **The sheet's prototype is the spec — including its defects, which you fix and report.** When the
  sheet ships a `Card / Calendar` (or OSD, notification, launcher) prototype, copy its construction
  verbatim: cell size, gap, radius, type sizes, tracking, label row. Then audit it, because those
  prototypes are drawn loosely: weekday initials placed at `cell.x + 12` sit off the cell centre for
  narrow letters, a 236 px frame holds content that ends at 242, and an "inverted" row keeps ink
  text on its ink fill. Centre by construction (`textAutoResize = 'NONE'`, width = cell,
  `textAlignHorizontal = 'CENTER'`), size the frame from the content, and take inversion from an
  accepted surface's active cell (ink fill + `onAccent` label), not from the swatch prototype. Name
  the fixes in the reply. Do not invent a different construction to dodge the defect, and do not
  ship the defect either. When a card's caption and its drawing disagree, **the caption is the
  spec and a sibling card breaks the tie**: the volume OSD drew its track at 100 % opacity while
  its own caption read `pista 22%`, and the brightness card drew the same track at `0.22` — copy
  the pair, not the outlier.
- **A panel's size is solved, not picked.** Width = content + 2 × `content/pad`; height = top pad +
  the stacked rows + bottom pad. The calendar's 7×36 + 6×2 = 264 grid plus 24 a side gives 312, and
  the arithmetic goes in the reply as one line (`312 = rejilla 264 + 2×24`), because the reviewer
  checks the sum without opening the file. Anything chosen because it is a round number gets
  re-opened.
- **A board's spacing is a grid, and this user's grid is wide.** Specimens sharing a page get
  **160 px between columns** and **96 px from a caption to the next specimen**, with the caption at
  **16 px** under its own piece; 80 and 40 read as "están muy cerca uno de otro" and come back.
  Re-space every piece already on the page, not just the new one — lay the whole board out from one
  `{name: [x, y]}` map in a single call, plus a `{caption text: [x, y]}` map for the mono captions,
  then compute the tightest **real** gap (only pairs that overlap on the other axis; a naive
  `y`-delta over unrelated columns reports a 12 px that is not there) and quote both numbers in the
  reply. The only tight pairs allowed are caption-to-its-specimen and the rows inside a panel.
- **One function owns two surfaces; the sheet documents one.** A "volume panel" is two different
  things: the OSD capsule the media keys raise, and the drop-down the bar's speaker icon opens. The
  sheet ships the first, so building the documented capsule and calling it the panel earns "falta el
  panel que se abre desde el topbar". Before building a named surface, say which of the two it is;
  when it is the one the sheet does not have, compose it **only** from documented primitives — panel
  container, `Slider`, `Select / menu` row, `surface/line` hairline, micro label + mono value — and
  map each module to its primitive in the reply, plus one line naming which strings are placeholder
  content. Composing from the vocabulary is the deliverable; inventing a new primitive is not.
- **A flow of states is the same panel repeated, not a new surface.** Credential entry, connecting
  and error are one 312-wide panel with a single module swapped, so build them as extra frames in
  the same column and the same light-then-dark order: the page then reads as a sequence instead of
  four unrelated cards. Take each state's construction from a sheet primitive, never from a
  drawing: focused field = 42 tall, radius 999, stroke 2 with a 1×18 caret at
  `18 + text.width + 2`; error = the same field at 1 px `signal/red` plus an 11 px message 6 px
  under it, primary action kept for retry; connecting = `Ring / track + arc` at 22 and stroke 2.5
  beside an 11 px muted status line, over the `Loading` indeterminate bar (track 264×4, segment
  84). Size each frame from its own stack (`312 × 222` connecting, `312 × 228` error) and put the
  sum in the reply.
- **Extend the documented icon set only for a semantic it lacks, then say so.** Status the eight
  bar glyphs cannot express — a private versus an open network — takes the same family one step
  further (`lock`, `lock_open` at 16, weight 600) in one fixed right-hand slot
  (`x = width − 26`) so the glyph column stays steady across rows, and the active `check` moves
  left into its own slot 24 px away rather than competing for the edge. Name the addition in the
  reply: the sheet documents exactly eight glyphs and the reviewer knows which ones.
- **A right-hand tag on a row states the consequence, not the action.** Asked for an indicative
  tag ("se creativo"), the slot that earns its ink is what the row costs or leaves behind —
  `SCREEN OFF`, `12 WINDOWS`, `BAT 82 %`, `KERNEL 6.12` — set in the micro-label recipe (9 px,
  +1.2 tracking, muted) on the same right rail as every other row (`x = width − pad − text.width`),
  inheriting the row's `signal/red` only when the row is destructive. Repeating the label, or a
  decorative word, is noise the reviewer discounts; offer the alternative criterion (shortcuts,
  bare numbers) as a one-line swap instead of building a second variant.
- **A footer legend sits low, and "un poco más abajo" is one 6 px step.** Keycap rows land with the
  cap's bottom **14 px** above the panel edge and their labels on the cap's optical centre; 20 px
  above reads as floating and gets sent back, and every later request to lower it is another 6 px,
  not a re-layout of the panel. Apply the same rule on every panel so a page of footers aligns.
- **A family's row geometry outranks one primitive's drift, and you name the one you kept.** The
  sheet's `Select / menu` item is 36 tall, radius 6, inset 9/12 while the caption beside it reads
  `campo 42 · fila activa en negativo`; a list family already built at 42/r8/10 across several
  siblings loses more by matching one card than by staying consistent. Keep the family, quote both
  sets of numbers in the reply, and offer the normalisation as a single call over every affected
  panel. Never mix heights inside a family, and never "fix" it one panel at a time.
- **A token with no value in one mode is substituted, then proved by contrast ratio.** The
  `track #C9CFC4` swatch exists only in the light palette, so a dark panel needs a stand-in:
  `surface/line #2E332D` against `#161916` measures 1.37:1 where the light pair measures 1.38:1, and
  that equality is the argument. Compute both ratios with relative luminance and quote them in the
  reply; do not let a vision pass talk you into "raising the contrast" of a track whose faintness is
  the spec, and do not substitute a token you cannot measure against its counterpart. The same test
  decides whether a hue may be the text: signal colours sit at 3.4–3.7:1 at 10 px on paper, so a
  level tag carries its hue in the 1 px stroke and a 14 % wash with the label in ink (recipe in
  `references/composition-recipes.md`).
- **One direction per round.** When the user rejects an approach and says where to go next
  ("borra el topbar, espera indicaciones"), delete what they named, report the resulting layer
  count, and stop. Emitting more variants of the rejected direction in the same turn spends their
  attention on what they already turned down.
- **A surface that only reports does not grow per-item actions.** The sheet's card is a drawing, not
  an interaction model: its notification card ships `Undo`/`Details`, but the bar's notification
  panel only displays, so those actions go and one global action (`CLEAR ALL`, full width, outside any
  scroll area) takes their place. Read the surface's role before copying a card's action row; when the
  list outgrows the token height, add a clipped viewport plus the `Scrollbar` primitive
  (thumb = track × visible/total) instead of stretching the panel.
- **Frame names carry no version prefix, and the theme suffix has to be true.** `Calendar panel /
  312 × 290 / Light` — not `V1 · …`, because there is only ever one version; the prefix comes back as
  "no hay más que una sola versión". And a frame labelled `Light` has to look light: the accent
  inversion belongs to surfaces the sheet draws inverted (OSD capsule, bar's active cell), not to a
  caption that would then contradict what the canvas shows.
- **Flag every invented value.** If the references carry no error colour and you add one, say so
  in the reply and mark it in the sheet caption; never let an invention pass as extracted.
- **One craft pass is not enough.** "Se ve poco trabajado" means alignment, consistent card
  heights, captions under each primitive, even tick spacing, optically centred numerals. Budget
  a second and third pass with screenshots between them.
- **Never claim a visual result you have not seen.** Every "hecho" in the reply needs a
  screenshot or a metadata/read-back behind it.
- **A deviation from the token file is a proposal, not a new truth.** When legibility pushes a
  value past the spec (`bar height 28` → 32), state the number, why it had to move, and what
  reverting costs (smaller mono, smaller icons) and let the user decide. Values invented because
  the source has no opinion (an error red in a monochrome reference, a derived dark palette) are
  labelled as invented in the reply and, when they live in the canvas, in the caption too.
- **A component ask is component-only.** "Solo el top bar" means the bar on its own board with a
  mono caption — no wallpaper, no mock window, no skeleton content behind it. Context belongs to
  the surface it belongs to: the Desktop page gets that scene when the Desktop is the ask. Mixing
  a mock into a component board reads as two deliverables on one canvas and gets rejected.
- **Centre the composed group, not its anchor.** A centred clock with the weekday hung to its left
  is off-centre by half the weekday's width; compute `x = W/2 − (day + gap + time)/2` and place
  both children from that. Centre each item vertically from its measured height
  (`y = (barH − item.height)/2`, unrounded — integers split a 15 px text node and a 22 px glyph
  onto 17 and 16 and the whole bar jitters), never from hand-picked 8/9/10 offsets. In a list or
  feed row the leading icon centres on the **text block** — `icon.y = (title.top +
  description.bottom)/2 − iconBox.height/2`, not the title's own line box: a 16–20 px glyph parked
  on the title reads high and comes back as "están alineados con el título, deberían estar en
  medio, entre el título y la descripción". Resolve it to a half pixel and verify on the render
  (ink-centre within 1 px of the block's centre), never by eye.
- **The icon system is one family at one weight.** This user's icons are Material Symbols Rounded
  at SemiBold (weight 600) — not the Regular default the family loads with, and not the Nerd
  Font glyphs. Their bar modules are volume, brightness, wifi, bluetooth, monitor, horizontal
  battery, psychology (AI) and task. When the weight or family changes, sweep *every* page:
  `for (const p of figma.root.children) { setCurrentPageAsync(p); findAll(TEXT) → fontName = … }`
  and return the per-page count so the reply can state how many nodes moved. Changing it in one
  screen only is the same defect the user just reported.
- **Respect scope statements.** "No crees capas por ahora" = variables and text styles only;
  prove it with `get_metadata` on the page showing an empty canvas.

## Pitfalls

Ready-made JS for superscript degrees, progress rings, tick-ring SVGs and non-clipping cards
lives in `references/composition-recipes.md`; the rules those recipes protect are below.

- **White blocks behind text**: auto-layout frames are created with a white fill. Set
  `fills = []` on every container, or the sheet looks like it was built in a text editor.
- **`resize()` resets sizing modes to FIXED**, so a card measured before `primaryAxisSizingMode
  = 'AUTO'` stays 40 px tall and clips its children. Resize first, then set the mode.
- **`layoutSizingHorizontal = 'FILL'` throws unless the node is already a child of an
  auto-layout frame** — `appendChild` before setting it, every time.
- **`node.rotation` pivots on the top-left corner**, not the centre: radial tick rings built
  from rectangles come out scalloped. Draw ornaments (tick rings, arcs) as SVG through
  `figma.createNodeFromSvg` and put live text on top.
- **Font families that do not exist**: `JetBrainsMono Nerd Font` and `Aeonik` are not in Figma.
  Probe with `figma.listAvailableFontsAsync()` and pick the closest real family
  (`JetBrains Mono`, `Geist`/`Inter Tight`), then say which substitution you made.
- **Choose families that ship in the target OS's official repos, not just in Figma.** Verify with
  `pacman -Si <pkg>` (or the distro equivalent) plus the AUR RPC, and report the install command.
  A family that only exists in AUR with a handful of votes is not a production pick for a
  redesign the user must install; prefer the repo package and state the tradeoff.
- **Every text mutation needs `await figma.loadFontAsync(...)` first**, including edits to
  existing nodes; otherwise the call dies with "unloaded font". That includes secondary fonts
  used inside one card — JetBrains Mono for a spec line, Material Symbols for an icon.
- **Icons without SVG**: `Material Symbols Rounded` renders ligatures (`home`, `volume_up`,
  `close`) as glyphs at any size. Cheap for standalone icons, but only if the family exists in
  Figma and is loaded; probe first, fall back to `createNodeFromSvg`. At SemiBold 600 some names
  still come back as a fallback box (`pause` did), so inspect the screenshot before trusting the
  glyph: draw solid marks as two rectangles (a pause is two 3×12 bars) and keep ligatures for the
  named glyphs you can see rendered.
- **Read only fields the plan object actually stores.** A section plan built as `{x, w}` answers
  `undefined` for `.c`; `resize(undefined …)` throws `Expected number, received NaN` and the whole
  transaction rolls back, so an 80-node strip vanishes over one missing key. Store the content
  width when you compute the plan, then read every later measurement back from that object.
- **`y` inside a nested frame is parent-relative.** Aligning a module to another's baseline with
  `a.y - b.y` when the two live in different parents gives a 0.5 px delta where the truth is −3:
  compute the offset from `absoluteBoundingBox.y` (both nodes already on canvas) and apply it to
  the child's local `y`.
- **A non-text child in a `BASELINE` auto-layout aligns by its bottom edge, not its centre.** A
  28 px ring dropped between 11 px and 20 px labels lands ~1 px below the axis. Build the row, read
  each frame child's `absoluteBoundingBox`, compute `dy = H/2 − (bb.y − bar.y + bb.height/2)` and
  shift the frame's *children* by `dy`; shifting the frame itself re-triggers layout and undoes the
  fix. Resizing such a child (26 → 28 px) also re-layouts the row — re-centre the row on the axis
  and re-run the nudge after every size change.
- **Re-appending an existing child reorders it.** `parent.appendChild(node)` on a node that already
  has that parent moves it to the end, so an "append to be safe" after creation silently puts the
  clock behind the seconds. Keep creation order or use `parent.insertChild(index, node)`.
- **A frame with no explicit variable mode inherits the collection's FIRST mode.** A file whose
  `Color` collection starts at `Farline Dark` renders every new "light" board dark: the fills
  resolve to the dark mode and the screenshot lies. Pin each board with
  `frame.setExplicitVariableModeForCollection(collection, modeId)` — both frames of a light/dark
  pair, never just the dark one. SVG marks imported with a literal hex need the same treatment:
  bind their `VECTOR.fills` to `text/ink` instead of baking `#292929`.
- **Icon-font advance width does not prove a ligature resolved.** A Material Symbols text node
  reports `width === fontSize` even for an invented name (`battery_std` measures like a real
  glyph). Verify the *drawn* glyph: render it at 88 px on a probe frame, download the screenshot
  and compute the ink bounding box in Python. The same probe catches the family trap —
  `battery_5_bar`/`battery_6_bar`/`battery_full` are VERTICAL, `battery_horiz_075` points LEFT,
  and only `battery_android_6` is a horizontal battery with the terminal on the right.
- **Glyphs from one family are not the same optical size.** Measured ink height as a fraction of
  the em: `brightness_6` 0.91, `task_alt` 0.86, `bluetooth`/`monitor`/`neurology` 0.77, `wifi`
  0.69, `volume_up` 0.70, `battery_android_6` 0.52. At one nominal size the battery reads a
  quarter smaller. Equalise by ink area, then re-centre the node on its slot centre instead of
  moving the slot; report the measured spread rather than claiming "same size".
- **A vision pass calls correct colour wrong — probe the pixels before "fixing" anything.** In one
  review it read an open padlock as closed, announced dark bullets as dark-on-dark, and failed a
  row that measured 15.4:1. Download the PNG, crop the region in original coordinates, tabulate
  min/median/max luminance in Python, and compute the WCAG ratio from the fills you actually set;
  vision text is a layout hint, the node data and the pixels are the evidence. Same for size
  questions: read `width`/`height` back from the tree, never from the description.
- **Measure a label before you size the pill around it.** `textAutoResize = 'WIDTH_AND_HEIGHT'` on
  creation, read `width`, then `resize(width + 40, 35)` and put the label at `x = 20`, `y = 11`.
  Computing the pill from an eye-estimated string width leaves the label loose in a wide button or
  touching the cap on the second line. The same measurement protects two texts sharing a band — a
  subtitle and a right-aligned action: require `sub.x + sub.width ≤ action.x − 24` and shorten the
  copy instead of moving the action; a subtitle ending at 250 beside an action at 263 is read as an
  overlap in review even when the boxes do not touch.
- **A block drawn after its text hides the text.** Inverting a module means creating the fill
  rect before the labels, or `parent.insertChild(indexOfFirstLabel, rect)` afterwards — a
  screenshot showing "an empty dark block" is this, not a fill problem.
- **Never put an icon-font glyph inline with text** (chip close, inline +/−, field suffix). Its
  advance box is far wider than the visible stroke, so an auto-layout row reserves dead space,
  the mark reads heavier than the label, and vertical centring lands on the line box rather
  than the letters. Use the typographic character (`×`, `+`, `−`) at a size that matches the
  label, or a tightly-bounded SVG; keep the flex the same size as the trailing padding.
- **Equalise control heights explicitly**: a mixed text+glyph row hugs to whatever the tallest
  child needs (13 px glyph → 32 px chip next to 28 px siblings). `resize(w, h)` then
  `counterAxisSizingMode = 'FIXED'` on every sibling, and align children with
  `counterAxisAlignItems = 'CENTER'` or `'BASELINE'`.
- **Renaming a section's text does not rename the frame.** After relabelling a label (font swap,
  renumbering), set `frame.name` too — the layer list is what a later session reads and a stale
  name contradicts the canvas.
- **Name text nodes by role, not by content.** A value text created as `'value 65'` is unfindable
  the moment the value changes, and a later pass that looks it up as `'value / VOL'` dies with
  `cannot read property 'width' of undefined` — and a failed call commits nothing, so the rest of
  that batch is lost too. Name at creation (`label / VOL`, `value / VOL`, `ws 02`) and resolve by
  that name afterwards.
- **A 1 px divider next to an inverted block is invisible.** A hairline drawn over the ink edge
  merges both cells into a single tab. Separate numbered cells with air (fixed pitch) and let the
  inverted block be the only boundary.
- **Wrap grids go ragged when cards hug their content.** Fix one stage height per row
  (measured from the tallest card) and keep the caption block identical, otherwise every row
  ends at a different Y and the sheet looks unfinished.
- **Never restack a stage by sorting its children on `y`.** A row of four power buttons shares one
  `y`, so a naive restack turns the horizontal row into a vertical tower that overflows the stage.
  Group by shared `x` first and only re-space the groups that are actual columns.
- **`figma.notify()` is not implemented** and `console.log` is not returned — `return` the data.
- **`figma.createText()` parents itself to the current page.** A text created only to read its
  `width` — a reduce over legend labels, a placeholder measurement — stays on the canvas at 0,0 as
  an orphan the moment the call returns; one build left six. Measure through a helper that appends
  to the target frame first, or sweep `page.children` for texts that match no expected caption
  before reporting the board.
- **Captions are derived from frame names, so rebuild them instead of deleting them by name.** A
  caption whose text equals `frame.name.replace(' / ', ' · ')` is caught by the same regex that
  removes a frame of that name, and half the page silently loses its labels. After any mass
  rebuild: delete every text child of the page, regenerate one caption per frame from its name,
  then assert `frames.length === texts.length` and no duplicated string before shipping.
- **A failed `use_figma` call commits nothing.** The script runs as one transaction: when it
  throws mid-way, the nodes it had already built are not on the canvas. Re-read the page before
  deleting anything — "clean up the half-built section" is usually a no-op — fix the real error
  (an unloaded secondary font, a `FILL` on an unappended child) and re-run the same script
  instead of rebuilding by hand what you assume it left behind.
- **Every read of a page that is not current lies — `children`, `length` and `findAll` alike.** A
  page holding a 1440×10077 frame answered `kids: 0`, and a font sweep over `figma.root.children`
  reported two populated pages out of seven because `findAll` on a page that was never made
  current returns an empty list. `await figma.setCurrentPageAsync(p)` before reading *any* subtree
  of it, then count from `page.findAll(...)` or re-read with `get_metadata`. `p.remove()` throws on
  the current page, so switch to a page that survives before deleting, guard
  `figma.root.children.length > 1`, and capture `{name, kids}` per page *before* removing so the
  reply can state what died.
- **The plugin sandbox is strict: declare every variable.** A bare `out = {}` dies with
  `ReferenceError: 'out' is not defined` before the first node exists, and the transaction commits
  nothing. `const`/`let` on every binding, including throwaway accumulators.
- **`get_metadata` with a page id dumps the entire subtree.** On a long style sheet that is
  thousands of nodes in one string; list `page.children` names and sizes with a read-only
  `use_figma` call first and ask `get_metadata` only for the frame you are about to touch.
- **`get_variable_defs` returning `{}` does not mean the file has no tokens.** A colour
  collection can be fully populated while the canvas is built from raw hexes, so the tool answers
  nothing about the node. Read the truth with one read-only `use_figma` call — `fills`,
  `strokeWeight` and `fontName` on known nodes, plus `getLocalTextStylesAsync()` — before
  designing against assumed values.

## Verification

```text
python3 -c "import sys; sys.path.insert(0, '<skill_dir>/scripts'); from figma_mcp import FigmaMCP; f=FigmaMCP(); print(f.call('get_metadata', {'fileKey': '<key>'}))"
```

Then: the page list matches the plan, `get_screenshot` of the sheet renders as designed, and a
read-back of every variable equals the source token file (compare channel values with a
0.002 tolerance — Figma stores floats).

Screenshots come back scaled to ≤1024 px on the long edge, so a 1440-wide screen is inspected at
1024 and a 10 px detail arrives as 7 px. For anything that small — tick spacing, optical
centring, a 1 px hairline — download the PNG and re-crop it with
`vision_analyze(region=[x1,y1,x2,y2])` in original-image coordinates instead of re-reading the
same downscaled frame.
