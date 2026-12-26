# Figma Plugin API recipes (use_figma)

Snippets for scripts run through the Figma MCP `use_figma` tool. All colors are 0-1 RGB; paint `color` has no `a` key (alpha is paint `opacity`). Always `return` created/mutated node IDs.

## Setup prelude

```js
const page = await figma.getNodeByIdAsync(PAGE_ID);
await figma.setCurrentPageAsync(page);
const cols = await figma.variables.getLocalVariableCollectionsAsync();
const byName = Object.fromEntries(cols.map(c => [c.name, c]));
const colorCol = byName['Color'];
const lightId = colorCol.modes.find(m => m.name === 'Light').modeId;
const darkId = colorCol.modes.find(m => m.name === 'Dark').modeId;
const allVars = await figma.variables.getLocalVariablesAsync();
const VM = {}; for (const v of allVars) VM[v.variableCollectionId + '|' + v.name] = v;
const CV = n => VM[colorCol.id + '|' + n];
const NV = (coll, n) => VM[byName[coll].id + '|' + n];
const numVal = v => v.valuesByMode[Object.keys(v.valuesByMode)[0]];
for (const f of [{family:'Inter',style:'Regular'},{family:'Inter',style:'Bold'},{family:'Inter',style:'Extra Bold'},{family:'IBM Plex Mono',style:'Medium'}]) await figma.loadFontAsync(f);
const ST = {}; for (const s of await figma.getLocalTextStylesAsync()) ST[s.name] = s;
```

## Create or rebuild a color collection with a chosen default mode

`collection.defaultModeId = id` throws `no setter`; recreate the collection. Back up values/scopes first.

```js
const snap = vars.map(v => ({ name: v.name, scopes: v.scopes.slice(), light: v.valuesByMode[lightId], dark: v.valuesByMode[darkId] }));
for (const v of vars) v.remove();
colorCol.remove();
const nc = figma.variables.createVariableCollection('Color');
const newLight = nc.modes[0].modeId;
nc.renameMode(newLight, 'Light');          // first mode is the default
const newDark = nc.addMode('Dark');        // returns mode id
for (const it of snap) {
  const nv = figma.variables.createVariable(it.name, nc, 'COLOR');
  nv.setValueForMode(newLight, it.light);
  nv.setValueForMode(newDark, it.dark);
  nv.scopes = it.scopes.length ? it.scopes : ['ALL_SCOPES'];
}
```

Color scopes: fills/strokes/effects use `['FRAME_FILL','SHAPE_FILL','STROKE_COLOR','EFFECT_COLOR']`; text ink adds `TEXT_FILL`. Never leave `ALL_SCOPES`.

## Paint, stroke, effect and numeric bindings

```js
function FV(node, name) { const v = CV(name); const b = v.valuesByMode[darkId]; const p = { type:'SOLID', color:{r:b.r,g:b.g,b:b.b}, opacity:(b.a??1) }; node.fills = [figma.variables.setBoundVariableForPaint(p, 'color', v)]; }
function strokeVar(node, name, weight = 2, align = 'INSIDE') { const v = CV(name); const b = v.valuesByMode[darkId]; const p = { type:'SOLID', color:{r:b.r,g:b.g,b:b.b} }; node.strokes = [figma.variables.setBoundVariableForPaint(p, 'color', v)]; node.strokeWeight = weight; node.strokeAlign = align; }
function shadowFx(node, o = {}) { const v = CV(o.varName || 'accent/primary'); const b = v.valuesByMode[darkId]; let e = { type:'DROP_SHADOW', color:{r:b.r,g:b.g,b:b.b,a:(b.a??1)}, offset:{x:o.x??4,y:o.y??4}, radius:0, spread:o.spread??0, visible:true, blendMode:'NORMAL' }; try { e = figma.variables.setBoundVariableForEffect(e, 'color', v); } catch (err) { /* record */ } return e; }
function bindRadius(node, v) { node.cornerRadius = Number(numVal(v)); try { node.setBoundVariable('cornerRadius', v); } catch (err) { /* keep literal */ } }
```

Padding/gap: set the numeric value first, then `try { node.setBoundVariable('paddingLeft', var) }`; on failure the literal value stays. `setBoundVariableForPaint` returns a new paint that must be reassigned; same for effects.

## Text helper with local styles

```js
function txt(parent, str, styleName, colorVar = 'text/ink', fill = false) {
  const t = figma.createText();
  t.textStyleId = ST[styleName].id;
  t.characters = str;
  FV(t, colorVar);
  if (parent) parent.appendChild(t);
  if (fill) { t.layoutSizingHorizontal = 'FILL'; t.textAutoResize = 'HEIGHT'; }
  return t;
}
```

`resize()` before setting sizing modes it resets; wrapping paragraphs use FIXED width + `textAutoResize = 'HEIGHT'` or FILL + HEIGHT as a child of auto layout. To pad a text node, place it in an auto-layout frame.

## Component set grid

```js
const comps = [];
for (let ci = 0; ci < cols.length; ci++) {
  const comp = make(null, cols[ci]);
  comp.name = 'State=' + cols[ci];
  comps.push(comp);
}
const setNode = figma.combineAsVariants(comps, page);
for (let i = 0; i < comps.length; i++) comps[i].x = i * (varW + gapX);
setNode.fills = []; setNode.strokes = []; setNode.clipsContent = false;
setNode.resize(cols.length * varW + (cols.length - 1) * gapX, varH);
parentFrame.appendChild(setNode);
```

- Variant names must include `Property=Value` to create variant properties.
- Column header wrapper width must be `>= varW` and fit the label or adjacent labels overlap.
- For a single-variant family, skip `combineAsVariants` and attach the COMPONENT directly.

## Absolute children inside a component or frame

```js
const c = figma.createComponent();
c.layoutMode = 'VERTICAL'; c.primaryAxisSizingMode = 'FIXED'; c.counterAxisSizingMode = 'FIXED';
c.resize(300, 28);
const track = box('Track', 'VERTICAL'); track.resize(300, 8);
c.appendChild(track);
track.layoutPositioning = 'ABSOLUTE';   // only valid after appendChild, parent layoutMode != NONE
track.x = 0; track.y = 10;
```

## Replace a missing glyph with a bound SVG vector

```js
const svg = figma.createNodeFromSvg('<svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M2.5 4.25L6 7.75L9.5 4.25" stroke="#A89984" stroke-width="2"/></svg>');
svg.fills = []; svg.strokes = []; svg.clipsContent = false;
for (const vec of svg.findAll(n => n.type === 'VECTOR')) {
  const v = CV('text/inkMuted'); const b = v.valuesByMode[darkId];
  vec.strokes = [figma.variables.setBoundVariableForPaint({ type:'SOLID', color:{r:b.r,g:b.g,b:b.b} }, 'color', v)];
  vec.strokeWeight = 2;
}
variant.appendChild(svg); oldTextNode.remove();
```

## Cleanup on a rejected direction

```js
for (const n of page.children.slice()) n.remove();                 // old canvas + its nested sources
for (const s of await figma.getLocalTextStylesAsync()) s.remove();
for (const c of (await figma.variables.getLocalVariableCollectionsAsync())) {
  if (c.name === 'Color') continue;                                 // keep the named collection
  for (const v of (await figma.getLocalVariablesAsync()).filter(v => v.variableCollectionId === c.id)) v.remove();
  c.remove();
}
```

Check after cleanup with a read-only call: `page.children`, remaining collections' modes/default/count, remaining text styles and variables. Modes order is fixed at creation; recreate the kept collection if its default mode must change.

## Palette-only board (Light + Dark from one collection)

Use when the brief scopes a page to the palette and nothing else: one root frame with two side-by-side mode panels, no specimens, no extra sections.

```js
const groups = [['Surface','surface/'],['Text','text/'],['Accent','accent/'],['On accent','onAccent/'],['Signal','signal/'],['ANSI','ansi/'],['Border','border/'],['Reading','reading/']];
const byGroup = groups.map(([label, prefix]) => [label, vars.filter(v => v.name.startsWith(prefix)).sort((a,b) => a.name.localeCompare(b.name))]);
const total = byGroup.reduce((n, g) => n + g[1].length, 0);
if (total !== vars.length) throw new Error('grouping mismatch'); // every token must land in a group
// panel: auto-layout vertical, padding 28, fill surface/raised, 1px stroke surface/borderStrong, layoutSizingHorizontal='FILL' in a horizontal row
// dark panel alone gets explicit Dark mode:
// darkPanel.setExplicitVariableModeForCollection(colorCol, darkId);
// swatch cell: fixed width, height hug
const sw = box('Swatch ' + v.name, 'VERTICAL'); sw.resize(200, 90); sw.primaryAxisSizingMode = 'AUTO'; sw.counterAxisSizingMode = 'FIXED';
// chip fill bound to the variable; hex caption from valuesByMode[modeId] (include alpha when < 1)
```

- 200 px cells + 14 px gaps give 5 columns in a ~1120 px panel; group swatches in a WRAP frame with `counterAxisSpacing = 14` so long groups break cleanly.
- The label hex must come from the panel's own mode id; a light-mode hex printed inside the dark panel is a data bug even when the chip fill is bound correctly.
- Expected root height for 58 tokens is roughly 2400–2500 px; a much shorter frame means the swatch cells collapsed (see the sizing-mode pitfall in SKILL.md).
- Delete any previous root before rebuilding the board; the page must hold exactly one child when done.

## Full-screen mock (SDDM / login screens)

Plain `FRAME` (layoutMode `NONE`), `resize(1920, 1080)`, `clipsContent = true`, fill bound to `surface/base`, explicit mode via `frame.setExplicitVariableModeForCollection(colorCol, modeId)`. Everything else is absolutely positioned children:

```js
// centered text: set characters first, then measure width
function text(parent, str, o) {
  const t = figma.createText();
  t.fontName = { family: o.family || 'Inter', style: o.style || 'Regular' };
  t.fontSize = o.size; t.lineHeight = { unit:'PERCENT', value: o.lh }; t.letterSpacing = { unit:'PIXELS', value: o.ls || 0 };
  t.characters = str; t.textAutoResize = 'WIDTH_AND_HEIGHT'; FV(t, o.color || 'text/ink');
  parent.appendChild(t); return t;
}
const title = text(scr, 'ARCH LINUX', { family:'IBM Plex Mono', style:'Medium', size:11, lh:140, ls:2.4, color:'text/inkMuted' });
title.x = Math.round(960 - title.width / 2); title.y = top;

// themed SVG icon: bind BOTH fills and strokes on every vector
function icon(parent, svg, colorVar, x, y) {
  const n = figma.createNodeFromSvg(svg); n.fills = []; n.strokes = []; n.clipsContent = false;
  const v = CV(colorVar); const b = v.valuesByMode[lightId]; const paint = { type:'SOLID', color:{r:b.r,g:b.g,b:b.b} };
  for (const vec of n.findAll(q => q.type === 'VECTOR')) {
    if (vec.fills && vec.fills.length) vec.fills = [figma.variables.setBoundVariableForPaint(paint, 'color', v)];
    if (vec.strokes && vec.strokes.length) vec.strokes = [figma.variables.setBoundVariableForPaint(paint, 'color', v)];
  }
  parent.appendChild(n); n.x = x; n.y = y; return n;
}
```

- Official marks: fetch the official SVG (Arch emblem = Simple Icons `archlinux.svg`, drop the trailing `M22.898…` TM subpath) and inline it with the display `width`/`height` attributes; fill/stroke colors in the SVG are only bind placeholders.
- Masked-input dots are ellipses: `figma.createEllipse(); resize(8,8);` positioned on a pitch; bind fill to `accent/primary`.
- Align the lock/eye visually by centering on the field box: `fieldY + Math.round((FIELD_H - iconH) / 2)`; the lock sits outside the field's left edge with a gap so the field itself stays centered on screen.
- Check the root frame height/width after build and remove any previous page children first when recreating the mock.

## Bar panel helpers (fixed card + absolute slider)

Auto-layout cards use a fixed counter axis and hug height; inner controls use fixed width 400. Build card/hero/text/row blocks with `box()` (AUTO/AUTO, then append + `layoutSizingHorizontal='FILL'` where appropriate) and fixed sizes via `resize()`.

```js
function box(name, dir = 'VERTICAL') { const f = figma.createFrame(); f.name = name; f.fills = []; f.strokes = []; f.clipsContent = false; f.layoutMode = dir; f.primaryAxisSizingMode = 'AUTO'; f.counterAxisSizingMode = 'AUTO'; f.itemSpacing = 0; return f; }

// 400×20 slider: track/fill/knob placed in a plain NONE-layout frame
function slider(parent, pct) {
  const s = figma.createFrame(); s.name = 'Slider ' + Math.round(pct * 100) + '%'; s.resize(400, 20); s.fills = []; s.strokes = []; s.clipsContent = false; parent.appendChild(s);
  const track = box('Track', 'HORIZONTAL'); track.resize(400, 6); track.primaryAxisSizingMode = 'FIXED'; track.counterAxisSizingMode = 'FIXED'; s.appendChild(track); track.x = 0; track.y = 7; FV(track, 'surface/line');
  const fill = box('Fill', 'HORIZONTAL'); fill.resize(Math.round(400 * pct), 6); fill.primaryAxisSizingMode = 'FIXED'; fill.counterAxisSizingMode = 'FIXED'; s.appendChild(fill); fill.x = 0; fill.y = 7; FV(fill, 'accent/tertiaryInk');
  const knob = box('Knob', 'HORIZONTAL'); knob.resize(16, 16); knob.primaryAxisSizingMode = 'FIXED'; knob.counterAxisSizingMode = 'FIXED'; knob.cornerRadius = 0; s.appendChild(knob); knob.x = Math.round(400 * pct) - 8; knob.y = 2; FV(knob, 'accent/primary'); SV(knob, 'surface/raised', 2);
  return s;
}
```

## Translucency and uniform icon replacement

- Paint-level `opacity` on a variable-bound SOLID fill can render fully opaque; apply translucency on the wrapper frame: `watermark.opacity = 0.06`.
- To normalize a family to one icon box, delete every old icon frame by name and rebuild each from a 24×24 SVG bound to its variable, inserting at the old index: `const idx = parent.children.findIndex(c => c.id === old.id); old.remove(); parent.insertChild(idx, n);`. Do not rescale old SVG frames.

## Panel variants: clone the base pair and mutate

Adding or editing a variant of an approved panel family: clone the approved Light/Dark pair and mutate it. Rebuilding from scratch is only for changing the shell geometry or replacing the whole view.

```js
const baseLight = await figma.getNodeByIdAsync('244:134');
const baseDark  = await figma.getNodeByIdAsync('244:420');
const card = baseLight.clone();          // lands in the same parent (page root)
card.name = 'Bar Panels · AI · One Plan · Light';
// ... mutate children ...
card.setExplicitVariableModeForCollection(colorCol, darkId); // set on the Dark clone, never assume it survived
```

- Every `characters` write — even one caption, number or tag — needs that node's font loaded in the same call. Load IBM Plex Mono Regular + Medium and Inter Regular + Semi Bold at the top of any patch script.
- `findAll(n => n.name.startsWith('Window '))` also returns the TEXT nodes named `Window label` / `Window percent` / `Window reset`. Filter `n.type === 'FRAME'` before calling `.findOne` / `.remove()` on the result, or it throws `not a function`.
- Page labels are page-level TEXT siblings repeating the frame name, so `page.children.filter(c => c.name.includes('Bar Panels · AI'))` matches them too. Capture the label nodes to keep before deleting the rest, and filter `c.type === 'FRAME'` for card-only operations.
- Position rows dynamically: `y1 = max(card.y + card.height for existing cards) + 260`; never hardcode a y from an earlier layout, since cards change height when labels or rows change.
- Bulk property removals over a page: loop `for (const fr of page.children) if (fr.type === 'FRAME')` and clear `fills` on the named wrappers; verify by reading back `page.findAll(n => n.name === 'Label box').length`.
- Write formatted numbers literally: in the plugin sandbox `(3000).toLocaleString('en-US')` returns `3000` without the separator; use `'580 / 3,000'`.
- Meter edits: `fill.resize(Math.max(1, Math.round(W * pct)), 6)` plus `FV(fill, 'signal/red')` for alarm; a zero state sets `fill.visible = false`; the fixed 38 px percent column still fits `100%`.
- Promote on request: delete the other cards AND their labels, rename the kept pair to the base pattern (`Bar Panels · AI · Light/Dark`), move it to the base row and retitle its labels.

## Panel-only pages (launcher grid, toast cards) and cropping

Overlay surfaces are pages of standalone cards, not 1920×1080 mocks. Create the page first, then build each card as an auto-layout frame and add a page-level label above it:

```js
const page = figma.createPage(); page.name = 'Notifications';
await figma.setCurrentPageAsync(page);
// card: VERTICAL, counterAxisSizingMode='FIXED' (width 380 or 904), primaryAxisSizingMode='AUTO'
// row pitch 320 for 380-wide cards (x pitch 460); row 0 = base pair, then Light variants, then Dark variants
const lab = figma.createText(); lab.fontName = {family:'IBM Plex Mono', style:'Medium'}; lab.fontSize = 22;
lab.lineHeight = {unit:'PERCENT', value:140}; lab.letterSpacing = {unit:'PIXELS', value:1.4};
lab.characters = card.name; lab.textAutoResize = 'WIDTH_AND_HEIGHT'; FV(lab, 'text/inkMuted');
page.appendChild(lab); lab.x = card.x; lab.y = card.y - 56;
```

- Action bar flush to the card bottom: the outer card is VERTICAL with padding 0 and gap 0; the content row carries its own `padding 16`; the bar is a 1 px `surface/line` rule plus a fixed-height (36) HORIZONTAL row of NONE-layout cells. Split cells by rounded boundaries `x0 = Math.round(i*W/n)`, `x1 = Math.round((i+1)*W/n)` and centre the label from measured size: `tx.x = Math.round((cw - Math.ceil(tx.width))/2); tx.y = Math.round((36 - Math.ceil(tx.height))/2)`.
- Crop a screen mock to the panel (what the user asks for on overlay surfaces): delete the `Scrim` layer, then for every remaining child subtract the card origin (`ch.x -= cx; ch.y -= cy`), `fr.resize(cardW, cardH)`, `fr.fills = []` and re-lay the frames on a pitch derived from the card size (904×696 cards at 984×956). Move each label with its frame.
- Decks/stacks: draw the front card and two inset layers behind it (offsets 8 and 16 px, width 364 / 348, same fill and stroke) so they show as two 8 px bottom bands; no offset shadows.
- When cloning a whole base card to make a new page variant, re-apply the explicit Dark mode on the clone (`setExplicitVariableModeForCollection`) — do not assume it survived.

## Instances in a showcase

Find a variant by name substring instead of guessing IDs; `comp.createInstance()` returns an instance. Instances inside a frame with an explicit variable mode (`frame.setExplicitVariableModeForCollection(collection, modeId)`) inherit that mode, which is a cheap way to prove token binding.
