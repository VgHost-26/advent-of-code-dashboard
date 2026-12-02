"""Shared helpers for AoC solution scripts: input reading + bench protocol.

Bench protocol (see scripts/benchmark.py):
    solution.py --bench [--input inputs/dayNN.txt] [--runs N]
prints exactly one JSON line:
    {"answers": {"1": "...", "2": "..."},
     "timings": {"1": [<ms>, ...], "2": [<ms>, ...]}}
timings are milliseconds (float), one per timed run, warmup excluded.

Solutions declare a module-level `PARTS` dict ({"1": part1, "2": part2|None})
so the benchmark orchestrator can import and run them in-process.

Sample debugging lives in the solution file: paste the sample into its
`EXAMPLE` const and run with no args (see template.py).
"""

import json
import os
import sys
import time

# python/ sits directly under the repo root
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resolve_path(path: str) -> str:
    """Try a path as given (relative to CWD), then relative to the repo root,
    so solution scripts can be run from anywhere."""
    if os.path.exists(path):
        return path
    rooted = os.path.join(ROOT_DIR, path)
    if os.path.exists(rooted):
        return rooted
    return path  # let open() raise the original error


def select_input(default_path: str, args: list[str] | None = None) -> tuple[str, str]:
    """Input selection used by run_cli: `--input PATH` / `--input=PATH` or a
    positional path win over the default; `--bench`/`--runs N` are ignored.
    Returns (resolved_path, text)."""
    args = args if args is not None else sys.argv[1:]
    path = default_path
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--input" and i + 1 < len(args):
            path = args[i + 1]
            i += 2
            continue
        if arg.startswith("--input="):
            path = arg.split("=", 1)[1]
        elif arg == "--runs" and i + 1 < len(args):
            i += 2
            continue
        elif arg.startswith("--runs="):
            pass
        elif not arg.startswith("-"):
            path = arg
        i += 1
    path = resolve_path(path)
    with open(path, "r") as f:
        return path, f.read()


def read_input(default_path: str, args: list[str] | None = None) -> str:
    return select_input(default_path, args)[1]


def bench(parse, parts: dict, data: str, runs: int = 10) -> dict:
    """Run the bench protocol in-process.

    parts: {"1": part1, "2": part2, ...} (None-valued parts are skipped).
    parse() runs once, untimed; only the part functions go inside the clock.
    One untimed warmup runs before the measured iterations.
    """
    parsed = parse(data)
    answers: dict[str, str] = {}
    timings: dict[str, list[float]] = {}
    for label, fn in parts.items():
        if fn is None:
            continue
        reference = fn(parsed)  # untimed warmup
        runs_ms = []
        result = reference
        for _ in range(runs):
            t0 = time.perf_counter_ns()
            result = fn(parsed)
            runs_ms.append((time.perf_counter_ns() - t0) / 1_000_000)
        answers[label] = str(result)
        timings[label] = [round(ms, 6) for ms in runs_ms]
    return {"answers": answers, "timings": timings}


def is_bench(args: list[str] | None = None) -> bool:
    args = args if args is not None else sys.argv[1:]
    return "--bench" in args


def bench_runs(args: list[str] | None = None, default: int = 10) -> int:
    args = args if args is not None else sys.argv[1:]
    for i, arg in enumerate(args):
        if arg == "--runs" and i + 1 < len(args):
            return int(args[i + 1])
        if arg.startswith("--runs="):
            return int(arg.split("=", 1)[1])
    return default


def run_cli(parse, parts: dict, default_input: str, example: str = "") -> None:
    """Main entry point for a `python dayNN/solution.py` invocation.

    With a non-empty `example` and no CLI args, solves the pasted sample
    instead (F5 debug); any flag goes down the normal input/bench path.
    """
    if example and not sys.argv[1:]:
        print("Solving with pasted example")
        parsed = parse(example)
        for label, fn in parts.items():
            if fn is None:
                continue
            print(f"Part {label}: {fn(parsed)}")
        return

    if is_bench():
        data = read_input(default_input)
        runs = bench_runs()
        stats = bench(parse, parts, data, runs)
        print(json.dumps(stats))
        return

    path, data = select_input(default_input)
    parsed = parse(data)
    print(f"Solving with input from {path}")
    for label, fn in parts.items():
        if fn is None:
            continue
        print(f"Part {label}: {fn(parsed)}")
