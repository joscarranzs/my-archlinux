---
name: figma_mcp_design_systems
description: Use when building Figma designs or tokens via MCP.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: design
    tags: [Figma, MCP, DesignSystem, Tokens]
    related_skills: [design_foundations_and_tokens, layout_and_component_craft]
---

# Figma MCP design systems

Builds and edits token collections, component libraries and proposal boards in Figma through the Figma MCP tools, grounded in the user's local theme files. The workflow prevents silent rollbacks, orphan nodes, stale collections and palette drift.

## When to Use

- Any request to create, change or delete Figma pages, variables, text styles, components or proposal sections through MCP.
- Syncing the desktop theme (`~/.dotfiles/theme/palette.json`, `scale.json`, `typography.json`) into Figma.
- Inspecting a Figma file's existing variables, modes, styles or node tree before editing.

Don't use for: deciding a visual style from zero or auditing accessibility of shipped screens; use `design_foundations_and_tokens` and `ux_flows_and_accessibility_qa`.

## Prerequisites

- Read the MCP skill resources before writing: `skill://figma/figma-use/SKILL.md`; for token or component library work also `skill://figma/figma-generate-library/SKILL.md`; for a composed visible design also `figma-generate-design`. Pass them in `skillNames` with the `resource:` prefix.
- `use_figma` requires `fileKey`, `code` and `description`; a call without `description` is rejected before running.
- Load `references/plugin-api-recipes.md` before writing scripts longer than a few lines.

## Procedure

1. Inspect before mutating. Run one read-only `use_figma`: existing page children, local variable collections with modes/values/scopes, local text styles, and available fonts. A wiped page still keeps variable collections and styles; treat them as live state, not as leftovers from the screenshot.
2. Anchor to the source of truth. Read palette keys/values from `~/.dotfiles/theme/palette.json` (Ocaso), geometry from `scale.json`, type ladder/tracking from `typography.json`. Never retype palette hex values from memory. If Figma and source disagree, source wins and the drift is reported. When the brief says to replicate another product's UI/UX (e.g. Omarchy), study its primary source first — repo tree, manual, theme templates, component code — and record the findings in `references/<product>_ui_language.md` before drawing anything; report the findings and wait for the go-ahead. A one-word style label is not enough: shallow style guesses get rejected and the user asks for research first.
3. Sync tokens. One `Color` collection with one variable per palette key, explicit scopes, one mode per theme. Keep the requested default mode first (Light for the current brief): Figma has no setter for default mode, so create the collection with that mode first (recipe).
4. Build components as COMPONENT_SETs, variants positioned manually then resized. Bind fills, strokes, radius, padding, gaps and effect colours to variables. Reuse the file's text styles when they exist; after a palette-only cleanup removed them, set `fontName`/`fontSize`/`lineHeight`/`letterSpacing` directly on mockup text and do not recreate token styles unless the task is the token library. Keep helper frames attached or delete them.
5. Validate from evidence. Screenshot each coherent section (`mcp__figma__get_screenshot`, download with curl, inspect the image) and check: only intended roots in `page.children`, variant counts, column header widths, missing glyphs, both-mode colour resolution. One post-fix screenshot is the final check.
6. Clean up on pivots. When a direction is rejected, delete its root canvas, its text styles and unused collections, keep only what the user names, and restore the requested default mode. A request for "solo la paleta" means the page holds only the palette board and the `Color` collection, nothing else. Verify counts afterwards.
7. Proposals of a screen in both versions. Build two full-bleed 1920×1080 frames side by side on the named page (`… · Light` and `… · Dark`), identical structure with every paint bound to `Color`. Force the modes on each frame with `setExplicitVariableModeForCollection(colorCol, lightId|darkId)` so the Dark one is real evidence of binding. Use the product's own chrome and official mark (for SDDM and the lock screen see `references/omarchy_ui_language.md`); do not add invented controls, power buttons, wordmarks or theme names — the login screen stays spare. Never lay the password field over a decorative watermark or logo: keep the mark above the field on the same centered axis.
8. Build the variant set in the same pass or right after the base pair when the brief asks for all states; when it names specific variants, build exactly those and wait for the next instruction (the user grows variant sets one request at a time). Cover the states the thing really has — the approved inventory per surface lives in `references/bar_panel_patterns.md` (calendar, volume, brightness, Wi-Fi, Ethernet) and `references/omarchy_ui_language.md` (SDDM, lock screen). When the brief says all possible variants, cover that inventory, not a token subset (e.g. Wi-Fi needs off, disconnected, scanning, no networks, connecting, passphrase, wrong passphrase, limited access, no adapter and hidden network; AI grew One Plan, No Plans, API Key Expired, Session Expired, Credits Full, At Limit and Out of Credits). Every state exists in Light and Dark. Variants already built by cloning the base pair can be mutated (texts, meters, removed blocks) instead of rebuilt; the recipe lives in `references/plugin-api-recipes.md`. A missing capability gets a plain-language reason (`NONE`/`N/A`/`EXTERNAL`/`UNSUPPORTED` on the header right plus one explanatory line), never an empty box or dead slider; a section with no data is omitted and the card hugs its content. Keep the approved inventory in those references.
9. Present frames with room and names. Labels sit above each frame as page-level mono 22 px `text/inkMuted` text repeating the layer name; screens use a 2200×1500 pitch (280 px horizontal / 420 px vertical gutters), 448-wide panel cards use 528 horizontal pitch (80 px gutter) and ≥600 vertical row pitch. Rows are Light then Dark, columns are variants. New panels append below earlier rows on the same page — never clear or reflow approved rows. Card/frame names use one clean pattern (`Bar Panels · Volume · No Apps · Light`); when a surface has modes, Mode comes before Variant (`Launcher · Light · Search`, `Notifications · Light · Critical`) and only the base pair drops the variant (`Launcher · Light`). Overlay surfaces (launcher grid, notification toasts, dialogs) are drawn as the PANEL ONLY: no 1920×1080 screen frame, no desktop background fill and no scrim. Crop the frame to the card, clear the frame fills, delete scrim layers, subtract the card origin from absolutely positioned children (popup, dialog) and lay the page at a pitch derived from the card size (904×696 launcher at 984×956 pitch; 380-wide toasts at 460×320).

## Pitfalls

- `use_figma` scripts are atomic on error: a thrown error rolls back the whole call, including mutations before the throw. On failure inspect the canvas; do not assume partial state exists.
- Every `createFrame`, `createComponent` and `createText` lands at the page root until appended. Unparented helpers become stray top-level layers; after building, inspect `page.children` and remove strays.
- `layoutPositioning = 'ABSOLUTE'` requires a parent whose `layoutMode` is not `NONE` and must be set after `appendChild`; append first, then set positioning, x and y.
- TEXT nodes reject layout/padding properties such as `paddingLeft`. Wrap the text in a frame when it needs padding.
- Assigning `defaultModeId` on a collection throws "no setter". Recreate the collection with the target default mode as the first mode; there is no reorder API.
- Load every font with `figma.loadFontAsync` in each call before editing `characters` or applying a style. Verify families and exact style strings with `listAvailableFontsAsync`; JetBrains Mono is not available in Figma, so preview with IBM Plex Mono and label it as a fallback.
- Glyphs missing from loaded fonts (`▾`, `⌘`, etc.) silently disappear. Replace the text node with a small vector from `createNodeFromSvg` and bind its stroke/fill to a variable.
- Binding helpers return new objects: `setBoundVariableForPaint` returns a paint, `setBoundVariableForEffect(effect, 'color', variable)` returns an effect. Store them back; wrap risky numeric bindings in try/catch and keep a literal fallback value.
- Narrow controls with long state names overlap in column headers. Width of the column header and variant cell must fit the longest label; widen cells and keep spacing consistent.
- `combineAsVariants` stacks variants at (0,0). Reposition each variant to its grid cell, then `resize` the set; single-variant families can stay plain COMPONENT nodes.
- `resize(w, h)` on an auto-layout cell sets the height FIXED too. For wrapping swatch cells, follow `sw.resize(200, 90)` with `sw.primaryAxisSizingMode = 'AUTO'` and `sw.counterAxisSizingMode = 'FIXED'`; otherwise every cell collapses to the literal height, rows overlap their captions and the root exports far shorter than its content. Sanity-check the root frame height after a repeated-grid build.
- Deleting a variable collection requires removing its variables first; local text styles use `.remove()`.
- The variables API is `figma.variables.*` only: `figma.variables.getLocalVariablesAsync()` works, `figma.getLocalVariablesAsync()` throws. Same for `getLocalVariableCollectionsAsync`.
- `createNodeFromSvg` returns a frame with `VECTOR` children; to theme an official mark or icon, bind both `fills` and `strokes` on every vector and clear the wrapper frame's fills/strokes before appending.
- One icon size per family means one nominal box and one stroke. SVGs authored at 44/20/16 looked visibly mismatched to the user; redraw every icon in a card family at 24×24 with 2 px strokes (check glyph included), bind every vector, and replace in place with `old.remove(); parent.insertChild(index, newNode)` so auto-layout order survives.
- Avoid duplicated affordances. No decorative icon left of a hero title when a right-side button/toggle already shows the glyph: remove it and let the title start flush at the content margin. The right side carries the state/value or the single action; the header percentage pairs with one 24 px status glyph. Every panel hero keeps a right-side glyph anchor (a 36×36 button, or a state value plus 24 px icon) and every variant carries it too; an empty right corner or a panel lacking the glyph looks off-family next to siblings.
- Opacity on a variable-bound SOLID paint on an SVG vector rendered opaque in screenshots; put translucency on the wrapper frame (`frame.opacity = 0.06`) for watermarks or ghost marks.
- A shared dimension change (field size, logo size, icon box) touches every variant: rebuild every frame of that page from the same constants in one atomic script after checking the page id rather than patching only the base pair. A failed `use_figma` call rolls back everything, so partial patch scripts waste a round-trip.
- Frame names drift when a label already contains the full prefix; build the name once (`'Bar Panels · Volume · No Apps · Light'`) instead of concatenating prefix + label.
- Fixed-width auto-layout rows must add up to the content width (400 in a panel card). Fixed children plus gaps that exceed it overflow silently and auto layout clips the trailing column (a 418 px row pushed the reset-time column past the right edge); when the fixed widths already total 400 do not also add a `layoutSizingHorizontal='FILL'` spacer. Check the screenshot's right margin against the card padding.
- Copy audit before closing: no header value may repeat a detail row already below it, a `N DETECTED` count must equal the blocks actually rendered, and a meter caption must state what the fill measures (credits used since the top-up vs credits left). The user reads the numbers first.
- Composite outline icons at 24 px: two outlined shapes that touch or cross (sun behind cloud) fuse into a blot at small sizes. Shrink and offset the inner shape, drop its rays in the 24 px copy, and keep at least 2 px of clear space between outlines; a 64 px hero tolerates detail the forecast row does not. Confirm in a zoomed screenshot before closing.
- Panel-only surfaces: the user wants overlay chrome (launcher grid, toasts, dialogs) drawn as the card alone — no desktop background frame, no scrim, no filled highlight box behind a selected label, no version caption. Keep the approved card dimensions and clear any frame fill after cropping.
- The user grows a panel variant set incrementally, one request at a time, and says which variant becomes principal: build only the variants briefed, keep waiting after each batch, and when a variant is promoted remove the rest and rename the kept pair to the base name.

## References

- `references/plugin-api-recipes.md`: tested Plugin API snippets for collections, bindings, effects, variant grids, SVG glyphs, absolute children, palette boards, full-screen mocks, panel-only overlay pages, cropping and cleanup.
- `references/omarchy_ui_language.md`: condensed Omarchy UI/UX study (tokens, components, desktop structure, login/SDDM source facts and approved mock decisions, key repo paths) for the Arch desktop proposal.
- `references/bar_panel_patterns.md`: approved Ocaso bar-panel card grammar, shared geometry, slider/chip/meter/button specs, per-panel structure and the variant inventory (calendar, volume, brightness, Wi-Fi, Ethernet, monitor, power, AI, weather, bluetooth).
- `references/omarchy_ui_language.md` also carries the approved Launcher page spec (apps grid 7×4, panel-only frames, selection = accent tile only, no label highlight, no version caption) and the Notifications page spec (380-wide toast cards, action bar, progress strip, deck, critical and hover states).

## Verification

`page.children` contains only the intended roots; collection modes, order and counts match the brief; no text styles remain from rejected work; palette values were compared against `palette.json`; the last screenshot of each changed section was inspected and shows no clipped text, overlaps or missing glyphs.
