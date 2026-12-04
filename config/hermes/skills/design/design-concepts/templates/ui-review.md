# UI Review — <screen or component>

Date:            <YYYY-MM-DD>
Reviewer:        <name>
Scope:           <routes/components/screens>
Build/commit:    <ref>
Viewport(s):     <320 / 768 / 1024 / 1440, zoom 100% and 200%>
Theme(s):        <light / dark / forced-colors>

## What it does

<One paragraph. The job of the screen in plain words.>

## Blockers

1. **[Blocker]** <effect in one line>
   - Where: <route/component/element>
   - Evidence: <ratio / px / keystroke path / screenshot path>
   - Why: <user impact>
   - Fix: <concrete change with values>
   - Verify: <command or interaction>

## Majors

1. **[Major]** …

## Minors

1. **[Minor]** …

## Nits

1. **[Nit]** …

## Measurements

| Pair / element | fg | bg | Ratio | Min | APCA Lc | Verdict |
|----------------|----|----|-------|-----|---------|---------|
| body text |  |  |  | 4.5 |  |  |
| muted text |  |  |  | 4.5 |  |  |
| input border |  |  |  | 3.0 |  |  |
| focus ring |  |  |  | 3.0 |  |  |

Target sizes measured: <min 24×24 AA, 44×44 touch>

## Passes

| Pass | Result | Notes |
|------|--------|-------|
| Job | pass/fail |  |
| Hierarchy | pass/fail |  |
| Structure | pass/fail |  |
| States | pass/fail | missing:  |
| Gates (contrast/keyboard/zoom/motion) | pass/fail |  |

## Not tested

<Screen reader, real device, dark theme, slow network — be explicit.>

## Fix order

1. <cheapest high-impact fix>
2. …
