---
name: code_optimization
description: Use when optimizing speed or memory of working code.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Performance, Profiling, Memory, Python]
    related_skills: [code_refactoring, code_generation]
---

# Code Optimization

Improves the speed, memory use or algorithmic complexity of code that already works, by measuring first and keeping observable behaviour identical. Needs existing tests or a baseline you write yourself; readability-only cleanup is `code_refactoring`.

## When to Use

- A workload is measurably too slow, allocates too much memory or scales badly with input size.
- The user asks to optimize, profile, benchmark or cut memory of a function, query or loop.
- A regression appeared after a change and you need evidence of where it comes from.

Don't use for: code that already meets its budget (premature optimization costs readability); cosmetic restructuring.

## Prerequisites

Working code with a reproducible command or test that exercises the slow path. Python stdlib profilers (`cProfile`, `timeit`, `tracemalloc`, `pstats`) are available; external tools (`perf`, `valgrind`) only if installed — check with `terminal` before planning around them.

## How to Run

Baseline → profile → change one hotspot → re-measure → tests green. Micro-benchmarks and numbers go in `templates/benchmark-log.md`; deeper recipes in `references/profiling-recipes.md`.

## Quick Reference

```bash
python -m timeit -n 1000 -r 5 -s "import mymod" "mymod.f(data)"   # snippet timing
python -m cProfile -s cumulative -m mypkg.cli                    # profile a run
python -m pytest -q                                              # behaviour gate
```

## Procedure

1. **Fix the goal and its budget.** Write the target from the user or the existing budget (e.g. "10k rows under 200 ms", "peak memory under 100 MB"); without a target there is no stopping point.
2. **Capture a baseline.** Run the workload 3-5 times and record wall time, CPU and peak memory with input size. For snippets use `timeit` and compare the `min` of repeats, not the mean: noise only inflates samples.
3. **Profile before touching code.** `cProfile -s cumulative` ranks functions by self and cumulative time; `tracemalloc` snapshots before/after rank allocations by line. Read the top 5 hotspots and ignore the noise tail. On Python 3.15+ prefer `profiling.tracing`; on 3.14 and older `cProfile` is the tool.
4. **Attack the algorithm and the biggest hotspot first.** Nested loops, repeated recomputation, copies and IO inside loops lose to complexity fixes by orders of magnitude; then memoize pure work, use set/dict lookups, built-ins (`sum`, `itertools`) and avoid useless copies.
5. **Change one thing at a time.** Re-run the benchmark and the behaviour tests; keep the change only if the gain exceeds noise and tests stay green.
6. **Re-measure end to end.** Confirm the target is met and nothing else regressed; report trade-offs (memory up, time down). Revert changes that did not pay off.
7. **Record the numbers.** Baseline and result in `templates/benchmark-log.md` with command, interpreter version and input size; write the summary with the measured gain.

## Pitfalls

- Never optimize from reading alone; intuition picks the wrong hotspot. Profile.
- `timeit` disables garbage collection during timing by default; re-enable it in the setup string if the workload depends on GC.
- A single timing run is noise: repeat 5 times, compare minima, and don't benchmark under heavy load.
- The pure-Python `profile` module is deprecated since Python 3.15 and removed in 3.17; `cProfile` remains as an alias to `profiling.tracing` there.
- Micro-optimizations that complicate code for a tiny gain are a net loss; keep readability unless the budget demands otherwise.
- Interpreted and CPython-specific tricks can break on interpreter upgrades; record the Python version in the benchmark log.

## Verification

The original tests pass unchanged, the benchmark log shows the target met with baseline and result on the same command and input, and every kept change has a measured gain.
