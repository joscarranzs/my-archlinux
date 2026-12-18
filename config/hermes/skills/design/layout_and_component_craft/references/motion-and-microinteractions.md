# Motion and microinteractions

Rules for movement in product UI: small, fast, purposeful, and removable. Grounded in WCAG 2.2 (2.2.2, 2.3.1, 2.3.3) and Material 3 motion easing.

## Durations and easing

| Token | Value | Used for |
| --- | --- | --- |
| micro | 100ms | hover tint, button press, checkbox tick |
| short | 200ms | tooltip, dropdown open, inline message reveal |
| medium | 300ms | drawer, popover, toast enter, expanding panel |
| large | up to 400ms | full-screen transition, route change |

- Easing: standard `cubic-bezier(0.2, 0, 0, 1)`; enter `cubic-bezier(0.05, 0.7, 0.1, 1)` (decelerate); exit `cubic-bezier(0.3, 0, 0.8, 0.15)` (accelerate).
- Exit is faster than enter (about 70% of the duration).
- Interaction feedback never exceeds 500ms; anything longer is read as lag.
- Animate `opacity` and `transform` only. Never animate `width`, `height`, `top`, `left` or `all`.

## What deserves motion

- State transitions: open/close, expand/collapse, selection change, error appearing.
- Spatial continuity: a panel that grows from its trigger, a toast that enters from its edge.
- Feedback: copy-to-clipboard confirmation, optimistic toggle, progress.
- Page-level transitions: subtle fade or shared-element transition, never a blocking intro animation.

What does not: decorative loops, parallax on scroll, auto-playing carousels, bouncing icons on routine saves, springy destructive dialogs, animated skeletons over 1s per cycle.

## Reduced motion

Any transform, parallax, autoplay or large-scale movement needs a reduced branch.

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

- Keep opacity feedback instant (<=100ms) so state changes remain perceivable.
- JavaScript animations check `window.matchMedia('(prefers-reduced-motion: reduce)')` and skip transforms; listen for changes.
- View Transitions API: wrap the call in the same media check.
- The preference is set at the OS level; it is the user's setting, not a suggestion. `prefers-reduced-motion: no-preference` is the correct guard when motion is opt-in.

## Accessibility limits

- Auto-moving, blinking or scrolling content that starts automatically, lasts more than 5 seconds and runs alongside other content needs pause/stop/hide controls (WCAG 2.2.2 A).
- Auto-updating content needs a pause/stop/hide or update-frequency control.
- Nothing flashes more than three times per second (2.3.1 A).
- Motion triggered by interaction that can cause discomfort (parallax, zoom, large pan) must be disableable (2.3.3 AAA target; treat as AA for craft).
- Animated loading indicators need an accessible text status alongside (`role="status"`), not only pixels.

## Choreography

- One thing moves at a time; stagger list items by 20-30ms at most, and only on first reveal.
- Entering elements fade in and translate <= 8px; exiting fade out without translation on dense screens.
- Dialogs scale from 0.96 to 1 over 200ms; backdrop fades 0 to 1 over 150ms.
- Toasts slide 8-16px from their edge plus fade; auto-dismiss no earlier than 5s, pause on hover/focus.
- Skeletons: a slow pulse (opacity 1 to 0.6, ~1.5s ease-in-out) or static blocks; never a fast shimmer under reduced motion.
- Hover transitions use micro duration; focus rings appear instantly (no transition on outline).

## Review questions

1. Does every animation have a named purpose from the list above?
2. Would removing it lose information or feedback? If not, remove it.
3. Is the reduced-motion branch tested with the OS switch on?
4. Does any animation run longer than 500ms, loop, or start automatically?
5. Does the UI stay usable if animations are disabled at the CSS and JS level?

## Sources

- MDN preferred-reduced-motion: https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion
- Material 3 easing and duration tokens: https://m3.material.io/styles/motion/easing-and-duration/tokens-specs
- WCAG 2.2.2 Pause, Stop, Hide: https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html
