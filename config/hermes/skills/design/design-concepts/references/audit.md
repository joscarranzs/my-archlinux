# Review Procedure

Reviewing is measurement plus judgement in a fixed order. Never start from "this looks
bad"; start from what the screen is for.

## Five passes, in order

1. **Job pass (no UI yet).** Read the screen as a user: where am I, what is this, what do I
   do next, what happens if I get it wrong. If those four answers need hunting, nothing
   below matters.
2. **Hierarchy pass.** Squint or blur. Reading order must match priority. One primary
   action. Three text tones maximum.
3. **Structure pass.** Spacing scale, grouping by proximity, alignment to a common edge,
   grid, max-width, density.
4. **State pass.** Enumerate every control; check hover, focus, active, disabled, loading,
   empty, error, success, read-only. Missing states are defects, not polish.
5. **Gate pass.** Contrast (measured), keyboard, zoom 200%, 320px reflow, reduced motion,
   labels, target sizes, colour-only meaning.

Only after the five passes, discuss aesthetics: type choice, color personality, radius,
shadows. Taste arguments are the last 10% of the work, and they cannot rescue a failed
first pass.

## Severity rubric

| Severity | Definition | Examples |
|----------|-----------|----------|
| Blocker | Prevents completing a primary task, or excludes a group of users | Contrast < 4.5:1 on body text in the main flow; keyboard trap; submit button unreachable; form loses input on error |
| Major | Task completes, but the user is misled or slowed measurably | No focus indicator; destructive action without confirmation or undo; error message far from the field; missing empty state |
| Minor | Friction or inconsistency, workaround exists | Two spacing values off-scale; hover only on one of a row of buttons; toast without `aria-live` |
| Nit | Subjective, no measurable impact | Radius 6 vs 8 in one place; icon optical size 1px off |

Weight by frequency and blast radius: a major defect on a screen used 200 times a day
outranks a blocker on a settings page nobody visits — but blockers on compliance surfaces
(auth, checkout, consent) always get fixed first.

## Evidence rules

A finding ships with at least one of:

- A measured value: contrast ratio, target size in px, timing in ms.
- A reproduction: keystrokes, viewport size, zoom, state.
- A screenshot or a DOM node reference for the exact element.

No evidence, no finding. "Feels cluttered" is a hypothesis to test, not a defect: trace it
to a spacing or count problem and state the number.

## Finding template

```
[SEVERITY] Title — one line, states the effect, not the taste
Where:     route/component/element
Evidence:  measured value, keystrokes, screenshot, or DOM path
Why:       user impact in one sentence
Fix:       concrete change (values, not adjectives)
Verify:    what to run or click to confirm it is fixed
```

## Report shape

1. One paragraph: what the screen does and what it does well (no flattery, just facts).
2. Blockers, majors, minors, nits — numbered, template above.
3. Measurements table (contrast pairs, target sizes, timing).
4. What was not tested and why (no screen reader available, no device, no dark theme).
5. Recommended order of fixes, with the cheap high-impact ones first.

## Honesty clauses

- If you did not run the check, say so; never imply verification you did not perform.
- Do not report a contrast value you did not compute.
- Do not claim a state exists because the CSS defines it; confirm it renders.
- Distinguish "violates WCAG 2.2 AA" (cite the SC) from "against my guidance" (style).
- Praise is not a deliverable; the fix list is.
