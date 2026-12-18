# Profiling and benchmarking recipes

Python stdlib tools below; external tools only if installed. Check with `command -v <tool>` through the `terminal` tool before relying on one.

## Timing snippets — timeit

```bash
python -m timeit -n 1000 -r 5 -s "import mymod; d = mymod.load()" "mymod.f(d)"
```

- Compare the minimum of the repeats; the Python docs advise against mean and standard deviation because noise only adds time.
- `timeit` temporarily disables garbage collection during timing; re-enable it in the setup string (`"gc.enable()"`) if the workload depends on GC.
- Setup runs once, the statement runs n times per repeat. Use identical setup for before and after.

## CPU profile — cProfile and pstats

```python
import cProfile
import pstats

pr = cProfile.Profile()
pr.enable()
run_workload()
pr.disable()
pstats.Stats(pr).sort_stats("cumulative").print_stats(20)
```

Or from the CLI:

```bash
python -m cProfile -s cumulative -m mypkg.cli
```

- `tottime` is the function's own time (true hotspot); `cumtime` includes callees (where overall time goes).
- High call counts on a small function point to caching or inlining; one large subtree points inside it or at the algorithm.

## Memory — tracemalloc

```python
import tracemalloc

tracemalloc.start(25)  # frames kept per trace

snap1 = tracemalloc.take_snapshot()
run_suspect_operation()
snap2 = tracemalloc.take_snapshot()

for stat in snap2.compare_to(snap1, "lineno")[:10]:
    print(stat)
print("current, peak bytes:", tracemalloc.get_traced_memory())
```

- `compare_to` shows growth per line; a leak shows the same lines growing across repeated runs.
- `get_traced_memory()` returns (current, peak) in bytes; `reset_peak()` resets the peak.
- Start tracing early (`-X tracemalloc=25` on the command line or `tracemalloc.start()` first) to catch import-time allocations.
- tracemalloc sees Python allocations only; RSS growth in C extensions needs `valgrind` or `perf`.

## Complexity before micro-tuning

- Measure input sizes n, 2n, 4n: time doubling suggests linear; quadrupling suggests quadratic (nested loop, repeated sort, linear membership in a list).
- Replace repeated linear membership with a `set` or `dict`; hoist invariants out of loops; stream instead of building large intermediates; sort once, not per item.
- Caching pays only when the same pure computation repeats — measure the hit rate.
- `dis` shows bytecode only when a CPython-level question remains after profiling; never start there.

## Benchmark hygiene

- Same machine, interpreter and input; at least 5 repeats; report min and spread.
- Warm up first (imports, caches); change one variable at a time.
- External options: `perf stat <cmd>` on Linux, `valgrind --tool=callgrind <cmd>`; ask before installing.

## Version note

Python 3.15 deprecates the pure-Python `profile` module (removal in 3.17) in favour of `profiling.tracing`; `cProfile` stays as a backward-compatible alias there. On Python 3.14 and older use `cProfile`.
