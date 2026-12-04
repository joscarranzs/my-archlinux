# Psychology of Interfaces

Design decisions are predictions about perception, memory and motivation. This file lists
the mechanisms that actually reproduce, the design move each implies, and the failure mode
when it is oversold.

## Perception: how the eye groups

Gestalt principles are not decoration theory; they are the reason spacing works.

| Principle | Mechanism | Design move | Failure mode |
|-----------|-----------|-------------|--------------|
| Proximity | Nearby elements are read as one group | Group with padding, not boxes | Equal gaps everywhere = no grouping |
| Similarity | Shared color/shape/weight = same kind | One visual language per element type | Styling a link like a button |
| Common region | A shared container implies membership | Cards for units, but don't nest them | Card inside card inside card |
| Closure | The mind completes interrupted shapes | Open lists, partial borders are legible | Over-outlining everything |
| Continuity | The eye follows lines and alignment | Align edges to a grid | Broken alignment lines |
| Figure/ground | Contrast decides what is object vs background | Dim the backdrop for overlays | Equal-contrast foreground and chrome |
| Common fate | Elements moving together are one thing | Stagger one group, not all items | Every element animating separately |

Practical consequence: **spacing is grouping**. Before adding a divider or a border, add
space. Only reach for a line when space alone cannot separate two groups that must sit
close together.

## Attention

- Vision is foveal in a tiny window; the rest is a low-resolution summary. People do not
  read a screen, they sample it and fixate. Design for sampling: short labels, visible
  structure, one strong entry point.
- **Salience beats intent.** The most visually distinct element gets the click, whether or
  not it is the most useful one. If a promo banner is louder than the checkout button, you
  built a banner ad.
- **Banner blindness** is learned: anything in a bordered rectangle at the top-right or a
  sidebar gets ignored. Put essential information in the flow, not in a "promo" shape.
- F-pattern and Z-pattern describe scanning of text-heavy pages, not a law. Structure
  (headings, bold key terms, short paragraphs) beats geometric placement.
- Motion attracts attention involuntarily. Use it on what changed, never on what should be
  ignored.
- Change blindness: a status that changes outside the user's focus is missed. Confirm
  consequential actions in place.

## Memory

- Working memory holds roughly **4 chunks** (Cowan), not the folkloric 7±2. Design for 3–4
  items per decision, not 7.
- **Chunking**: group by meaning. `+1 202 555 0143` is readable; `12025550143` is not.
- **Recognition over recall** (Nielsen #6): show options instead of requiring remembered
  commands; keep recent items, history, autocomplete, prefilled values.
- **Progressive disclosure**: reveal complexity on demand. Show the 5 fields that matter,
  put the 12 advanced ones behind "Advanced". Wrong when the hidden part is the one most
  users need.
- Serial position: people remember the first and last item of a list. Put the default
  action first, the escape last, the forgettable middle in the middle.
- Interruption costs re-orientation. Preserve state across navigation and reload; never
  discard input without asking.

## Decision and effort

- **Hick–Hyman**: decision time grows with the logarithm of the number of equally likely
  choices. Fewer, better-labelled options beat more options. Grouping and defaults reduce
  the effective count.
- **Choice overload** is real mainly when options are hard to compare or the cost of a
  wrong pick is high. Fix with comparison affordances, not by hiding features.
- **Fitts's law**: time to hit a target grows with distance and shrinks with size. Put the
  frequent action near the content it acts on, make it big, and never place destructive
  actions adjacent to frequent ones.
- **Doherty threshold**: feedback under ~400 ms keeps flow; delays beyond that need
  visible progress and optimistic UI where safe.
- **Goal-gradient**: effort accelerates near a visible goal. Show progress (steps, quota,
  completion), and make the first step trivial.
- **Zeigarnik**: unfinished tasks stay salient — useful for progress indicators and
  "continue where you left off". Do not weaponize it with fabricated urgency; effect sizes
  in the wild are modest and trust costs are real.
- **Defaults win.** Most people accept the default. Choose the ethical default, not the
  profitable one, and make opt-outs symmetric.
- **Anchoring**: the first number seen frames the rest. Show the realistic plan first, the
  reference price honestly, never a fake crossed-out price.
- **Loss framing** and **urgency** ("only 2 left") change behaviour and destroy trust when
  invented. If the scarcity is not true, it is a dark pattern.

## Judgement and trust

- **Aesthetic–usability effect**: attractive interfaces are judged more usable and their
  flaws are forgiven. This is a reason to design well, not a licence to skip usability.
- **Peak–end rule**: an experience is remembered by its most intense moment and its ending.
  End flows with a confirmation and a clear next step; the middle can be plain.
- **Von Restorff**: the distinct item is remembered. Use one distinct element per view —
  that is your primary action.
- **Halo and consistency**: one weak screen contaminates the whole product's credibility.
  Reuse recipes; drift reads as negligence.
- **Trust signals** that work: real content, visible state, honest copy, determinism,
  reversibility, explicit prices, no surprise steps.
- **Forgiveness**: undo beats confirmation. Confirmation dialogs are clicked away blind;
  undo is used.

## Dark patterns: know them to refuse them

Recognize and name these; never ship them.

- Confirmshaming ("No thanks, I like paying more").
- Roach motel: easy to enter, hidden exit, or cancellation by phone only.
- Forced action: creating an account to see a price.
- Sneaking: items added to a cart, pre-ticked subscriptions, hidden fees revealed at the
  last step, drip pricing.
- Nagging and obstruction: repeated interstitials, cookie walls that block content.
- Fake urgency, fake scarcity, fake social proof.
- Asymmetric opt-out: one click to accept, twelve to refuse.

Ethical line: the same mechanism that reduces friction for the user's own goal is fine;
the same mechanism that reduces friction against the user's interest is manipulation. Test
it by asking whose goal the friction serves.

## Applying this without turning it into a lecture

1. Name the mechanism you are relying on (e.g. "proximity groups the panel controls").
2. State the observable effect you expect.
3. Verify it: does the screenshot read that way for someone who was not in your head?
4. If the mechanism is being used to push rather than to help, drop it.

Never present a psychological effect as a guarantee. Effect sizes vary, context decides,
and a UI that only works because of a trick breaks the moment the trick is noticed.
