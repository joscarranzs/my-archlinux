# Structure, duplication and boundaries

## Duplication: knowledge, not text

The rule is about **knowledge**: if a business rule changes, how many places must
change with it? That is the count that matters. Two identical `map` calls in
different modules that will never change together are not duplication; unifying
them creates a coupling that outlives the coincidence.

- **Rule of three.** Duplicate once, watch it. The third copy is proof the concept
  is real: extract it then, with the domain name it earned.
- **Extract the knowledge, not the shape.** Move the whole rule (the constant, the
  order of checks, the rounding) into one owner and call it, instead of adding a
  `mode` parameter that pretends to serve both callers:

```js
// Debris: one function, two behaviours, four modes and counting
function total(items, { withTax, withDiscount, isRefund }) { }

// Structure: one owner per rule, composed where the use case lives
subtotal(items);            // -> applyDiscount(subtotal, coupon)
withTax(amount);            // -> the use case reads as the business process
```

- **Coincidental similarity stays duplicated.** Two pieces that look alike today
  but belong to different domains will diverge; merging them guarantees an
  `if (isLegacyFlow)` inside six months.

## Module boundaries

- **One reason to change per module.** If two features edit the same file for
  unrelated reasons, the boundary is drawn wrong.
- **Direction is one-way.** The domain knows nothing about UI, HTTP or the DB
  driver. Imports pointing back up the stack are how a "small change" becomes a
  full-stack diff.
- **Small interface, big implementation** (deep module). A six-method interface
  over a thirty-line class is a wrapper; a two-method interface over four hundred
  lines of real logic is a service.
- **Interfaces at boundaries you own.** Not one interface per class. An abstraction
  with exactly one implementation and no test double is a layer tax: delete it
  until the second implementation (or the mock) exists.
- **Export less.** Every public symbol is a promise. Default to internal/private;
  widen when a real caller needs it.
- **No hidden globals.** A singleton holding mutable state is coupling with a
  friendly name. Pass what you need, or take the dependency explicitly.

## Layout: one axis at a time

Pick one organising axis and hold it.

- **By feature** (the sane default once there is more than a handful of features):
  `orders/{api,service,store,types}`, `billing/{...}`. A change stays in one
  directory; deleting a feature deletes a directory.
- **By layer** (`controllers/`, `services/`, `repositories/`): fine for small or
  strongly convention-driven stacks, painful at scale because every feature edit
  touches three far-apart folders.

Mixing both — `src/services/orders/` next to `src/orders/utils.ts` — is how nobody
finds anything. New code follows the existing axis; if the axis is wrong, migrate in
a dedicated change, never in a feature diff.

## Files

- One primary concept per file, and the file named after it. `order-total.ts`
  exporting `subtotal`, `applyDiscount`, `withTax` is fine; `helpers.ts` is where
  code goes to be forgotten.
- A file past ~300 lines usually holds more than one concept. Find the seam before
  adding line 301.
- Related things close, unrelated things apart: distance in the tree should predict
  distance in meaning.

## Dead code and debris

Delete on sight, in its own commit:

- Unused functions, exports, parameters, imports, feature flags stuck on.
- Commented-out code and `// removed:` breadcrumbs. Git has the history and the
  blame; the file is not an archive.
- Debug prints: `console.log`, `var_dump`, `dbg!`, commented `sleep` calls.
- `TODO` without an owner and a condition. `TODO: move to the queue once <event>`
  is a note; `TODO: fix this` is a stain.
- Defensive checks for impossible states. If it truly can happen, the contract is
  wrong: encode it in the type or fail loudly at the boundary.

## Comments

Write a comment only for the **why**: a non-obvious invariant, a workaround with a
link to the bug, a deliberate performance choice, a licence or a citation.
Everything that restates *what* the code does is rot with a countdown — the code
changes, the comment does not.

```js
// Bad: restates the code, and will soon be wrong
// increment the retry counter
retries += 1;

// Good: explains what the reader cannot infer
// Provider caps concurrent uploads at 4; a 5th request is dropped, not queued.
const maxParallelUploads = 4;
```

## Consistency

Match the file, then the module, then the repo — in that order. A different pattern
is a proposal, not a private choice: either adopt it everywhere in the same series
of commits, or use the existing one. Style debates belong to the formatter's config,
not to the pull request.
