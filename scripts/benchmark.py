"""Cross-language benchmark runner.

Finds days 1-N x enabled languages, runs each solution in bench mode
(parse untimed, 1 warmup + N in-process timed runs per part), aggregates
median+min, cross-checks answers between languages and writes
dashboard/src/data/benchmarks.json.

Usage:
    python scripts/benchmark.py [--runs N] [--days 1,2,3] [--langs go,python]
    (python3 if available; Windows `python scripts\\benchmark.py`; `aoc bench`)

Languages/toolchains come from scripts/languages.py; a language whose
toolchain is not installed is skipped with a warning (not a hard failure).
"""

import argparse
import importlib.util
import json
import os
import shutil
import statistics
import subprocess  # noqa: S404
import sys

import languages

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_DIR = os.path.join(ROOT_DIR, ".bench-build")
OUTPUT_FILE = os.path.join(
    ROOT_DIR, "dashboard", "src", "data", "benchmarks.json"
)

CONFIG = languages.load_config()
LANGUAGES = languages.enabled_languages(CONFIG)
TOTAL_DAYS = CONFIG.get("total_days", 12)
RUNS = 10
UNSOLVED_MARKER = "% unsolved"


def is_solved(day: int, lang: str) -> bool:
    solution = os.path.join(
        ROOT_DIR, lang, f"day{day:02d}", languages.solution_filename(lang)
    )
    if not os.path.exists(solution):
        return False
    with open(solution, encoding="utf-8") as f:
        return UNSOLVED_MARKER not in f.read()


def missing_toolchain(lang: str) -> list[str]:
    meta = languages.LANGUAGES[lang]
    return [tool for tool in meta["toolchain"] if shutil.which(tool) is None]


# --------------------------------------------------------------------------
# shared helpers
# --------------------------------------------------------------------------

def _run_bench(command: list[str], day: int, runs: int) -> dict | None:
    input_path = os.path.join(ROOT_DIR, "inputs", f"day{day:02d}.txt")
    result = subprocess.run(
        [*command, "--bench", "--input", input_path, "--runs", str(runs)],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=False,
    )
    if result.returncode != 0:
        print(f"  bench failed ({' '.join(command[:2])}...): "
              f"{result.stderr.strip()[:200]}")
        return None
    for line in reversed(result.stdout.strip().splitlines()):
        try:
            return json.loads(line)
        except json.JSONDecodeError:
            continue
    print(f"  no JSON line in output of {' '.join(command[:2])}...")
    return None


def _compile(command: list[str], label: str) -> bool:
    result = subprocess.run(
        command,
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=False,
    )
    if result.returncode != 0:
        print(f"  {label} compile failed: {result.stderr.strip()[:300]}")
        return False
    return True


def _exe(path: str) -> str:
    """Windows compiled artifacts use `.exe`; no-op elsewhere."""
    return path + ".exe" if os.name == "nt" and not path.endswith(".exe") else path


def _out_dir(day: int, lang: str) -> str:
    path = os.path.join(BUILD_DIR, f"{lang}_day{day:02d}")
    os.makedirs(path, exist_ok=True)
    return path


# --------------------------------------------------------------------------
# per-language adapters (return bench stats or None)
# --------------------------------------------------------------------------

def bench_python(day: int, runs: int) -> dict | None:
    """In-process: import the module and time the part functions directly."""
    solution = os.path.join(ROOT_DIR, "python", f"day{day:02d}", "solution.py")
    sys.path.insert(0, os.path.join(ROOT_DIR, "python"))
    try:
        spec = importlib.util.spec_from_file_location(f"aoc_day{day:02d}", solution)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        import common

        with open(os.path.join(ROOT_DIR, "inputs", f"day{day:02d}.txt"), encoding="utf-8") as f:
            data = f.read()
        parts = getattr(module, "PARTS", None) or {
            "1": module.part1,
            "2": getattr(module, "part2", None),
        }
        return common.bench(module.parse, parts, data, runs)
    finally:
        try:
            sys.path.remove(os.path.join(ROOT_DIR, "python"))
        except ValueError:
            pass


def bench_go(day: int, runs: int) -> dict | None:
    binary = _exe(os.path.join(BUILD_DIR, f"go_day{day:02d}"))
    if not _compile(
        ["go", "build", "-o", binary, f"./go/day{day:02d}"], "go"
    ):
        return None
    return _run_bench([binary], day, runs)


def bench_cpp(day: int, runs: int) -> dict | None:
    binary = _exe(os.path.join(BUILD_DIR, f"cpp_day{day:02d}"))
    if not _compile(
        [
            "g++", "-O2", "-std=c++17", "-I", "cpp",
            f'-DDAY_SOLUTION="day{day:02d}/solution.cpp"',
            f'-DDAY_INPUT="inputs/day{day:02d}.txt"',
            os.path.join("cpp", "harness.cpp"),
            "-o", binary,
        ],
        "g++",
    ):
        return None
    return _run_bench([binary], day, runs)


def bench_java(day: int, runs: int) -> dict | None:
    out = _out_dir(day, "java")
    srcs = [
        os.path.join("java", f"day{day:02d}", "solution.java"),
        os.path.join("java", "AocRunner.java"),
    ]
    if not _compile(["javac", "-d", out, *srcs], "javac"):
        return None
    return _run_bench(["java", "-cp", out, "Solution"], day, runs)


def bench_javascript(day: int, runs: int) -> dict | None:
    solution = os.path.join("javascript", f"day{day:02d}", "solution.js")
    return _run_bench(["node", solution], day, runs)


def bench_typescript(day: int, runs: int) -> dict | None:
    solution = os.path.join("typescript", f"day{day:02d}", "solution.ts")
    # Type stripping is native in node >= 22.6; the flag is accepted there too.
    stats = _run_bench(["node", "--experimental-strip-types", solution], day, runs)
    if stats is None:
        # Older/newer node without the flag: try plain execution.
        stats = _run_bench(["node", solution], day, runs)
    return stats


def bench_csharp(day: int, runs: int) -> dict | None:
    out = _out_dir(day, "csharp")
    solution = os.path.join(ROOT_DIR, "csharp", f"day{day:02d}", "solution.cs")
    runner = os.path.join(ROOT_DIR, "csharp", "AocRunner.cs")
    project = os.path.join(out, "aoc.csproj")
    with open(project, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "<Project Sdk=\"Microsoft.NET.Sdk\">\n"
            "  <PropertyGroup>\n"
            "    <OutputType>Exe</OutputType>\n"
            "    <TargetFramework>net8.0</TargetFramework>\n"
            "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>\n"
            "    <AssemblyName>aoc</AssemblyName>\n"
            "    <Nullable>disable</Nullable>\n"
            "    <ImplicitUsings>disable</ImplicitUsings>\n"
            "  </PropertyGroup>\n"
            "  <ItemGroup>\n"
            f"    <Compile Include=\"{solution}\" />\n"
            f"    <Compile Include=\"{runner}\" />\n"
            "  </ItemGroup>\n"
            "</Project>\n"
        )
    built = os.path.join(out, "bin")
    if not _compile(
        ["dotnet", "build", project, "-c", "Release", "-o", built,
         "--nologo", "-v", "q"],
        "dotnet",
    ):
        return None
    return _run_bench(["dotnet", os.path.join(built, "aoc.dll")], day, runs)


def bench_rust(day: int, runs: int) -> dict | None:
    binary = _exe(os.path.join(BUILD_DIR, f"rust_day{day:02d}"))
    if not _compile(
        ["rustc", "-O", "-o", binary,
         os.path.join("rust", f"day{day:02d}", "solution.rs")],
        "rustc",
    ):
        return None
    return _run_bench([binary], day, runs)


def bench_php(day: int, runs: int) -> dict | None:
    solution = os.path.join("php", f"day{day:02d}", "solution.php")
    return _run_bench(["php", solution], day, runs)


def bench_kotlin(day: int, runs: int) -> dict | None:
    out = _out_dir(day, "kotlin")
    jar = os.path.join(out, "aoc.jar")
    srcs = [
        os.path.join("kotlin", f"day{day:02d}", "solution.kt"),
        os.path.join("kotlin", "AocRunner.kt"),
    ]
    if not _compile(
        ["kotlinc", *srcs, "-include-runtime", "-d", jar], "kotlinc"
    ):
        return None
    # `solution.kt` compiles to the `SolutionKt` facade class.
    return _run_bench(["java", "-cp", jar, "SolutionKt"], day, runs)


ADAPTERS = {
    "python": bench_python,
    "go": bench_go,
    "cpp": bench_cpp,
    "java": bench_java,
    "javascript": bench_javascript,
    "typescript": bench_typescript,
    "csharp": bench_csharp,
    "rust": bench_rust,
    "php": bench_php,
    "kotlin": bench_kotlin,
}


# --------------------------------------------------------------------------
# aggregation / reporting
# --------------------------------------------------------------------------

def aggregate(stats: dict, runs: int) -> dict:
    """Bench stats -> {part: {median_ms, min_ms, runs, answer}}."""
    out = {}
    for label, answer in stats["answers"].items():
        ms = stats["timings"][label]
        out[label] = {
            "median_ms": round(statistics.median(ms), 6),
            "min_ms": round(min(ms), 6),
            "runs": runs,
            "answer": answer,
        }
    return out


def verify_answers(day: int, day_out: dict) -> list[str]:
    """Cross-language answer check; returns warnings."""
    warnings = []
    for label in sorted({p for lang in day_out.values() for p in lang}):
        answers = {}
        for lang, parts in day_out.items():
            if label in parts:
                answers.setdefault(parts[label]["answer"], []).append(lang)
        if len(answers) > 1:
            warnings.append(
                f"day {day} part {label}: answers disagree {answers}"
            )
    return warnings


def load_existing() -> dict:
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                pass
    return {}


def main() -> int:
    parser = argparse.ArgumentParser(description="AoC benchmark runner")
    parser.add_argument("--runs", type=int, default=RUNS)
    parser.add_argument("--days", type=str, default=None, help="comma list, e.g. 1,2")
    parser.add_argument("--langs", type=str, default=",".join(LANGUAGES))
    args = parser.parse_args()

    langs = [l.strip() for l in args.langs.split(",") if l.strip()]
    unknown = [l for l in langs if l not in languages.LANGUAGES]
    if unknown:
        print(f"Unknown language(s): {', '.join(unknown)} — "
              f"valid: {', '.join(languages.LANGUAGES)}")
        return 2
    days = (
        [int(d) for d in args.days.split(",")]
        if args.days
        else list(range(1, TOTAL_DAYS + 1))
    )

    os.makedirs(BUILD_DIR, exist_ok=True)
    benchmarks = load_existing()
    all_warnings = []

    for day in days:
        day_out = benchmarks.get(str(day), {})

        for lang in langs:
            if not is_solved(day, lang):
                if str(day) in benchmarks and lang in benchmarks[str(day)]:
                    del benchmarks[str(day)][lang]  # solution was removed
                continue

            missing = missing_toolchain(lang)
            if missing:
                print(f"day {day} [{lang}] skipped — {missing[0]} not found")
                continue

            print(f"day {day} [{lang}] ...", end=" ", flush=True)
            adapter = ADAPTERS.get(lang)
            stats = adapter(day, args.runs) if adapter else None
            if stats is None:
                print("failed")
                continue

            day_out[lang] = aggregate(stats, args.runs)
            part_summary = " | ".join(
                f"p{k}: {v['median_ms']:.4f}ms (min {v['min_ms']:.4f})"
                for k, v in day_out[lang].items()
            )
            print(part_summary)

        all_warnings += verify_answers(day, day_out)
        benchmarks[str(day)] = day_out

    with open(OUTPUT_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(benchmarks, f, indent=2)
        f.write("\n")
    print(f"\nWrote {OUTPUT_FILE}")

    if all_warnings:
        print("\nANSWER MISMATCHES (dashboard will show these as errors):")
        for w in all_warnings:
            print(f"  {w}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
