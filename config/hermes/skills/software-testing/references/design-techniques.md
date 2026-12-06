# Design techniques

Test cases derived by intuition cover the paths the author thought about — which are exactly the
paths that already work. The standard techniques exist to find the cases nobody thought about,
with far fewer cases than brute force.

## Equivalence partitioning

Split each input into classes that should behave identically, then test **one value per class**.

Example — an age field accepting 18–65: valid class 18–65; invalid classes `<18` and `>65`; plus
`non-numeric` and `empty`. Five cases instead of a hundred, and the boundaries are handled
separately (below).

Use for: input ranges, string categories, permission roles, states of an entity.

## Boundary value analysis

Defects cluster at the edges. For every boundary test the value itself, the one just inside, and
the one just outside.

For `18 ≤ age ≤ 65`: test 17, 18, 19, 64, 65, 66. For a list: empty, one element, max, max+1. For
a string: empty, one char, max length, max+1, unicode. For time: midnight, month end, leap day,
DST switch.

This is the single highest-yield technique in business software.

## Decision tables

When several conditions combine into different outcomes, tabulate them and make sure every
combination is covered or explicitly impossible.

| Member | Balance ≥ price | Item in stock | Outcome |
| --- | --- | --- | --- |
| Y | Y | Y | charge, ship |
| Y | Y | N | charge, backorder |
| Y | N | Y | reject: insufficient funds |
| N | — | — | reject: not a member |

The dash is a real finding: it says "this condition is irrelevant here", which is a requirement
you can check with the author.

## State transition testing

For anything with a lifecycle (order, subscription, ticket, session): list the states and the
legal transitions, then test:

- every legal transition once,
- every illegal transition (cancel a shipped order, resume a deleted account),
- the states where a timeout or concurrent action can land.

Most "impossible" production bugs are illegal transitions the code allowed.

## Pairwise / combinatorial

When several independent parameters each have several values, full combinations explode. Test all
**pairs** of values — most defects come from one or two interacting parameters — and add the
specific triples the domain makes dangerous.

Use for: configuration matrices, browser × feature × role combos, form fields that interact.

## Use case and scenario testing

One test per user journey, end to end, from the user's intent to the observable result. Few of
these, and only for journeys whose failure would matter. Their value is integration coverage, not
volume.

## Error guessing and exploratory testing

Structured intuition, still disciplined:

- List the classic failures for the domain: null, duplicate submit, back button, retry, concurrent
  edit, clock skew, large payload, unicode, expired token, wrong tenant.
- Timebox exploratory sessions and keep notes; a bug found becomes a case and a regression test.
- Attack your own code: "what would I do to break this if I were hostile or careless?".

## Choosing the technique

| Situation | Technique |
| --- | --- |
| Ranges, categories, roles | Equivalence partitioning + boundaries |
| Several conditions combining | Decision table |
| Lifecycle, statuses | State transition |
| Many independent parameters | Pairwise |
| A journey the product exists for | Scenario, end to end |
| Unknown unknowns | Exploratory, timeboxed |

## Checklist

- [ ] Each requirement produced at least one class and its boundaries.
- [ ] Combined conditions tabulated; dashes explained.
- [ ] Illegal transitions tested, not just legal ones.
- [ ] Parameter combinations reduced by pairwise, not by guesswork.
- [ ] Exploratory sessions timeboxed and documented.
- [ ] Every case has an expected result that could be wrong.
