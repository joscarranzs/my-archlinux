# Functions

A function is a claim about a piece of behaviour. The claim has to be small enough
to be true.

## Size and shape

- **One job.** If the name needs "and", the body has two jobs. Split.
- **One screen.** Target <= 20-25 lines. A function you must scroll to reason about
  is a function you will break.
- **Nesting <= 2.** Guard clauses at the top, happy path unindented:

```go
func publish(post Post) error {
    if post.Title == "" {
        return ErrMissingTitle
    }
    if post.AuthorID == 0 {
        return ErrMissingAuthor
    }
    return store.Insert(post) // the actual job, at indentation zero
}
```

  The same logic as a pyramid is four levels deep and reads as a maze.
- **Uniform abstraction level.** One line calling `db.Query`, the next splitting a
  string with `strings.Split`, the next deciding business rules: three altitudes in
  one body. Push the low-level parts down.
- **Parameters <= 3.** Beyond that, an object with a name carries the same data and
  reads better at the call site. Three params threaded through five functions are
  not three values — they are a thing.

## Flags and modes

A boolean parameter that changes what the body does is two functions wearing one
coat.

```js
// Before: every call site reads save(doc, true) and means nothing
function save(doc, asDraft) { /* two different lives inside */ }

// After
function saveDraft(doc) { }
function publish(doc) { }
```

Use an options object when the flags are legitimate and orthogonal
(`{ notify: true, dryRun: false }`), never for a single switch that selects a whole
different path.

## Command vs query

A function either changes state or answers a question. Both at once is where the
surprises live: the getter that creates a row, the `save` that also validates and
sends mail.

- Query: no side effects, safe to call twice, cheap enough to call in a loop.
- Command: mutates, returns nothing or an acknowledgement, and states its effect in
  the name (`sendWelcomeEmail`, `archiveStaleSessions`).

## Errors

- No sentinel returns (`-1`, `""`, `null`) for "it failed" — the caller forgets and
  the failure becomes silent data corruption. Return an error type, throw, or make
  the type non-optional (`Option`, `Optional`, two-value return).
- No swallowed exceptions. A `catch` that logs and continues is a decision: write
  the sentence that justifies it, or let it propagate.
- Fail at the boundary. Validate input where it enters, then trust it inside;
  re-checking the same impossible state in every layer hides which layer owns what.
- Messages say what failed, with which value, and what to do. `Invalid input` is a
  shrug; `code=42 unknown, expected one of [A, B, C]` is a fix.

## Purity where it pays

Push logic into pure functions (input -> output, no I/O, no clock, no globals) and
keep a thin shell that does the I/O. Pure parts are the ones worth testing, and they
test without mocks. Time, randomness and the network are parameters of the shell,
not ambient guests of the core.

## Not every block needs a function

Extraction follows a **named concept**, not a line count. `isExpired(token)` earns
its name. `doPart2()` extracted only because the body was long does not: it moves
the puzzle instead of solving it. Extract when you can name the piece with domain
words, when it is used twice, or when it needs its own test.

## Checklist

- [ ] Could the name drop "and"?
- [ ] Fits one screen, nesting <= 2?
- [ ] Does every parameter earn its place, ordered input first, config last?
- [ ] Any flag parameter hiding two functions?
- [ ] Any function that both mutates and answers?
- [ ] Are errors visible, typed and specific?
- [ ] Is the interesting logic pure and testable without mocks?
