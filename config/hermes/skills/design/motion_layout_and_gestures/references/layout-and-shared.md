# Layout animations and shared elements

How Motion animates layout changes using transforms (FLIP-style) and how to wire shared elements correctly. Sources: motion.dev layout animations and MotionConfig docs, checked on Motion 15.x.

## The two props

| Prop | Meaning | Use |
| --- | --- | --- |
| `layout` | Animate an element's size and position when its layout changes after a render | Reorder lists, expand/collapse, flex alignment switches, tab content |
| `layoutId` | Match two different elements so the new one animates from the old one's box | Shared element transitions: card to modal, tab underline, avatar to header |

- `layout` can animate values CSS cannot tween, such as switching `justify-content` between `flex-start` and `flex-end`.
- Motion implements layout animation with `transform` only; when an element starts moving it gets a compositor layer (`will-change: transform`) that Motion limits adaptively to keep frame rate.
- A layout change must be caused by a React render (state change, list change, class toggle). Layout changes from CSS-only hover do not trigger it.
- `layout` works for width/height, column count, ordering, adding or removing items.

## Shared layout (`layoutId`)

```tsx
{items.map((item) => (
  <motion.li key={item.id} layoutId={`card-${item.id}`} />
))}
```

- When a new component mounts with a `layoutId` that an existing component already has, it animates out from the old box.
- If both are on the page at once, Motion crossfades between them; that is expected.
- To animate back to the origin, keep the outgoing element mounted inside `AnimatePresence` until exit completes.
- The transition defined on the element you animate **to** is used (open transition on the modal, close transition on the trigger).
- Ids must be unique per logical element; reusing a literal id in two lists makes elements travel between them.
- Wrap sibling layouts that affect each other but do not re-render together in `<LayoutGroup>` so changes are detected across the group.
- `layout` is measured relative to the parent; it does not account for page scroll unless told to.

## Scrollable and fixed containers

- Add `layoutScroll` to any scrollable ancestor: `<motion.div layoutScroll style={{ overflow: "scroll" }}>`. Without it, measurements are taken in the wrong scroll coordinates and the animation starts offset.
- Add `layoutRoot` to a fixed-position ancestor so children are measured against the page scroll: `<motion.div layoutRoot style={{ position: "fixed" }}>`.
- Apply them on the element that actually scrolls or is fixed, not on the item.

## Customising and taming distortion

- Dedicated layout curve: `transition={{ ease: "linear", layout: { duration: 0.3 } }}`.
- `transition.layout.path: arc()` curves the trajectory instead of a straight line; works for shared `layoutId` transitions too.
- Size-proportional weight: `transition={{ type: "spring", visualDuration: 0.4, bounce: 0.2, mass: "auto" }}`; damping scales with mass so bigger elements settle later with the same bounce.
- Motion scales the box during size animations, which visually distorts children. Options: add `layout` to the children so Motion counter-scales them, or use `layout="position"` to animate only position and let the size snap (correct for images that change aspect ratio).
- Animate `opacity` and colour on a separate transition from layout: `transition={{ layout: {...}, opacity: { duration: 0.2 } }}`.
- Layout animation is disabled automatically when `<MotionConfig reducedMotion="user">` and the OS setting is on; no manual guard needed for `layout` itself.

## Performance notes

- Layout animations are transform-driven and interruptible, unlike the native View Transitions API which crossfades screenshots and blocks interaction.
- Avoid animating `box-shadow`, `filter` or `border-radius` in the same element as `layout`; the scaled box distorts them. Animate them on a child or use a pseudo-element.
- Many simultaneous layout animations on long lists are costly; stagger visibility or virtualise instead of animating hundreds of rows.
- Don't put `layout` on an element whose parent changes `transform` every frame (marquee, parallax); combine layout only with static or layout-managed transforms.

## Checklist

1. Is the moving element the one that owns `layout` or `layoutId`?
2. Does any scrollable ancestor need `layoutScroll`, any fixed one `layoutRoot`?
3. Are children distorted by the scale, and if so is `layout="position"` or child `layout` applied?
4. Are `layoutId`s unique and paired with `AnimatePresence` for return transitions?
5. Does the layout spring use `visualDuration` + `bounce` (and optionally `mass: "auto"`)?
6. With reduced motion on, does the element snap without moving?

## Sources

- Layout animation: https://motion.dev/docs/react-layout-animations
- AnimatePresence: https://motion.dev/docs/react-animate-presence
- MotionConfig: https://motion.dev/docs/react-motion-config
