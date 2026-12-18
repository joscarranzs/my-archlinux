# Reproduction case

- Bug in one sentence: <input → expected vs actual>
- Test: `<path>::<test_name>`
- Command: `<runner> <path>::<test_name> -x -vv`
- Observed failure: `<Exception or assertion line>`
- Why it is the bug (not a harness error): <...>
- Expected once fixed: <assertion that will pass>
- Determinism: 3/3 runs, isolated from network/time/order
