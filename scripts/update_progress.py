"""Updates dashboard/src/data/progress.json from solution files.

Scans `<lang>/dayNN/solution.*` for every language enabled in aoc.json,
infers per-language completion from the parts actually implemented (stubs
are detected via "TODO: solve part" markers / constant-return bodies), and
merges with existing data so manual flags are never downgraded. Day status
follows stars.json (the manual source of truth).

Also (re)writes dashboard/src/data/languages.json so the dashboard only
shows enabled languages.

Usage:
    python3 scripts/update_progress.py [--days 1,3,4]
"""

import argparse
import ast
import json
import os
import re

import languages
import scraper

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "dashboard", "src", "data")

DEFAULT_CONFIG = {
    # No hardcoded year: current calendar year; aoc.json / `aoc init` overrides.
    "year": languages.DEFAULT_YEAR,
    "total_days": languages.DEFAULT_TOTAL_DAYS,
    "languages": languages.DEFAULT_LANGUAGES,
}

DEFAULT_TOTAL_DAYS = languages.DEFAULT_TOTAL_DAYS


def load_config():
    config_path = os.path.join(ROOT_DIR, "aoc.json")
    config = dict(DEFAULT_CONFIG)
    if os.path.exists(config_path):
        try:
            with open(config_path, encoding="utf-8") as f:
                config.update(json.load(f))
        except (json.JSONDecodeError, OSError):
            pass
    return config


CONFIG = load_config()
LANGUAGES = languages.enabled_languages(CONFIG)
EXTENSIONS = {lang: languages.LANGUAGES[lang]["ext"] for lang in LANGUAGES}

PY_STUB_RE = re.compile(r"# TODO: solve part")


def solution_path(day, lang):
    return os.path.join(
        ROOT_DIR, lang, f"day{day:02d}", languages.solution_filename(lang)
    )


# --------------------------------------------------------------------------
# Part-implementation detection ("stub" = template placeholder body)
# --------------------------------------------------------------------------

def _read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def python_implemented(path):
    src = _read_text(path)
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return {}
    lines = src.splitlines()
    result = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name not in ("part1", "part2"):
            continue
        seg = "\n".join(lines[node.lineno - 1: node.end_lineno or len(lines)])
        # Stub iff: docstring + single `return 0`/`return None`, or TODO marker
        stmts = [
            s for s in node.body
            if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)
                    and isinstance(s.value.value, str))
        ]
        constant_only = (
            len(stmts) == 1
            and isinstance(stmts[0], ast.Return)
            and isinstance(stmts[0].value, ast.Constant)
        )
        result[node.name[4:]] = not (constant_only or PY_STUB_RE.search(seg))
    return result


def _block_implemented(block):
    """Shared stub check for brace languages: strip comments, blanks,
    `_ = ...` / `(void)p;` no-op lines and TODO markers, see if anything real
    beyond a bare `return 0` remains."""
    for line in block.splitlines():
        s = line.strip()
        if not s or s.startswith(("//", "/*", "*", "#")):
            continue
        if "TODO" in s or s.startswith(("_ =", "(void)", "let _ =", "val _")):
            continue
        if re.fullmatch(r"return\s+\d+[A-Za-z_]*;?", s):
            continue
        return True
    return False


def _skip_string(src, i):
    """`src[i]` is a quote: return the index just past the closing quote."""
    quote = src[i]
    i += 1
    n = len(src)
    while i < n:
        if src[i] == "\\":
            i += 2
            continue
        if src[i] == quote:
            return i + 1
        i += 1
    return i


def _skip_comment(src, i):
    """`src[i]` starts a // or /* comment: return the index past it."""
    if src.startswith("//", i):
        nl = src.find("\n", i)
        return len(src) if nl < 0 else nl
    end = src.find("*/", i + 2)
    return len(src) if end < 0 else end + 2


def _matching_paren(src, i):
    """`src[i]` == '(': return the index of its matching ')'."""
    depth = 0
    n = len(src)
    while i < n:
        c = src[i]
        if c in "\"'`":
            i = _skip_string(src, i)
            continue
        if src.startswith("//", i) or src.startswith("/*", i):
            i = _skip_comment(src, i)
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _brace_body(src, brace):
    """`src[brace]` == '{': return the body text until its matching '}'."""
    depth = 0
    i = brace
    n = len(src)
    while i < n:
        c = src[i]
        if c in "\"'`":
            i = _skip_string(src, i)
            continue
        if src.startswith("//", i) or src.startswith("/*", i):
            i = _skip_comment(src, i)
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return src[brace + 1:i]
        i += 1
    return src[brace + 1:]


def _part_body(src, part, part_sig):
    """Body of the definition of `partN`, or None.

    Skips call sites (e.g. `return part1(p);`) by requiring the signature to
    be followed by a `{` block (optionally after a return type / `throws`).
    Brace matching ignores strings and comments, so indented methods inside
    classes (Java/C#/Kotlin) work the same as top-level functions.
    """
    pattern = part_sig.format(part=part)
    for m in re.finditer(pattern, src):
        open_paren = src.find("(", m.start())
        if open_paren < 0:
            continue
        close_paren = _matching_paren(src, open_paren)
        if close_paren < 0:
            continue
        i = close_paren + 1
        n = len(src)
        # Skip whitespace/comments and an optional return type (`: Long`,
        # `-> i64`, `throws X`) until the body starts or this is a call site.
        while i < n:
            c = src[i]
            if c in " \t\r\n":
                i += 1
                continue
            if src.startswith("//", i) or src.startswith("/*", i):
                i = _skip_comment(src, i)
                continue
            if c == "{":
                return _brace_body(src, i)
            if c in ";,=":
                break  # call site or expression body -> keep searching
            i += 1
    return None


def brace_implemented(path, lang):
    src = _read_text(path)
    part_sig = languages.LANGUAGES[lang]["part_sig"]
    result = {}
    for part in ("1", "2"):
        body = _part_body(src, part, part_sig)
        result[part] = body is not None and _block_implemented(body)
    return result


def implemented_parts(path, lang):
    if languages.LANGUAGES[lang]["stub"] == "python":
        return python_implemented(path)
    return brace_implemented(path, lang)


def parse_solution(sol_file, lang):
    with open(sol_file, "r", encoding="utf-8") as f:
        content = f.read()
    lines = content.splitlines(keepends=True)

    comment = languages.LANGUAGES[lang]["comment"]
    start_marker = f"{comment} % start"
    end_marker = f"{comment} % end"

    highlight_ranges = []
    current_start = -1
    for i, line in enumerate(lines):
        stripped = line.strip()
        if start_marker in stripped:
            current_start = i + 1  # start after the marker
        elif end_marker in stripped and current_start != -1:
            highlight_ranges.append([current_start, i])  # end before the marker
            current_start = -1

    return {"content": content, "highlight_ranges": highlight_ranges}


def load_stars():
    stars_file = os.path.join(DATA_DIR, "stars.json")
    if os.path.exists(stars_file):
        try:
            with open(stars_file, encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            pass
    return {}


def save_stars(stars):
    stars_file = os.path.join(DATA_DIR, "stars.json")
    with open(stars_file, "w", encoding="utf-8", newline="\n") as f:
        json.dump(stars, f, indent=2)
        f.write("\n")
    print(f"Updated {stars_file}")


def scan_progress(days=None):
    progress_file = os.path.join(DATA_DIR, "progress.json")
    existing_progress = {}
    if os.path.exists(progress_file):
        try:
            with open(progress_file, encoding="utf-8") as f:
                existing_progress = json.load(f)
        except json.JSONDecodeError:
            pass

    stars = load_stars()
    all_days = range(1, CONFIG["total_days"] + 1)
    scan = days or []
    session = scraper.get_session_cookie()
    stars_dirty = False

    for day in all_days:
        if scan and day not in scan:
            continue
        day_key = str(day)
        # setdefault (not get): insert fresh days so an empty progress.json
        # still gets populated; mutations below persist into existing_progress.
        day_data = existing_progress.setdefault(day_key, {
            "day": day,
            "status": "not_started",
            "languages": [],
            "solutions": {},
        })

        found_languages = []
        for lang in LANGUAGES:
            sol_file = solution_path(day, lang)
            if not os.path.exists(sol_file):
                continue
            found_languages.append(lang)

            merged = day_data.setdefault("solutions", {}).setdefault(lang, {})
            parsed = parse_solution(sol_file, lang)
            merged["content"] = parsed["content"]
            merged["highlight_ranges"] = parsed["highlight_ranges"]

            # completion: manual True is preserved, stub code can upgrade False
            impl = implemented_parts(sol_file, lang)
            inferred = impl.get("2", False)
            merged["completed"] = merged.get("completed", False) or inferred

        day_data["languages"] = found_languages

        # Star sync: answer markers are personalized, so only with a session
        # cookie; (not-yet-complete days with code) refetch to detect new
        # answers between commits. Completed days (2 stars) stop re-fetching.
        star_count = int(stars.get(day_key, {}).get("stars", 0) or 0)

        # Task text is NOT persisted (AoC asks not to redistribute puzzle
        # text): fetched pages are used transiently for star detection and
        # titles only. Refetch rules: missing title, or (with a session)
        # started days that could have earned answers since (sync runs
        # until a day reaches 2 stars).
        should_fetch = False
        if not day_data.get("title"):
            should_fetch = True
        elif session and found_languages and star_count < 2:
            should_fetch = True

        if should_fetch:
            print(f"Fetching task info for day {day}...")
            info = scraper.fetch_task_info(day)
            if info:
                if info.get("title"):
                    day_data["title"] = info["title"]
                if session:
                    # Answer markers ("Your puzzle answer was") are outside
                    # <article class="day-desc">; scan the FULL transient page.
                    page_html = info.get("page_html") or info.get("html") or ""
                    detected = scraper.detect_stars(page_html)
                    if detected > star_count:
                        stars[day_key] = {"stars": detected}
                        stars_dirty = True
                        star_count = detected
                        print(f"  day {day}: {detected} star(s) detected "
                              f"from your AoC answers")

        # Never write the fetched puzzle text onto disk.
        day_data.pop("html", None)
        day_data.pop("page_html", None)
        day_data.pop("raw_html", None)

        # Day status follows stars.json (manual 0/1/2 per day, now answer-
        # synced when a session is configured), with files only able to
        # push "not_started" -> "in_progress".
        if not found_languages and star_count == 0:
            day_data["status"] = "not_started"
        elif star_count >= 2:
            day_data["status"] = "completed"
        else:
            day_data["status"] = "in_progress"

    if stars_dirty:
        save_stars(stars)

    return existing_progress


def write_dashboard_config(config):
    """dashboard/src/data/config.json: event meta consumed by lib/data.ts."""
    try:
        year = int(config.get("year", languages.DEFAULT_YEAR) or languages.DEFAULT_YEAR)
    except (TypeError, ValueError):
        year = languages.DEFAULT_YEAR
    try:
        total_days = int(config.get("total_days", DEFAULT_TOTAL_DAYS) or DEFAULT_TOTAL_DAYS)
    except (TypeError, ValueError):
        total_days = DEFAULT_TOTAL_DAYS
    payload = {
        "year": year,
        "total_days": total_days,
        "title": "Advent of Code",
        "aoc_base": "https://adventofcode.com",
    }
    path = os.path.join(DATA_DIR, "config.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")
    print(f"Updated {path}")
    return path


def update_dashboard_data(data):
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
    output_file = os.path.join(DATA_DIR, "progress.json")
    with open(output_file, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2)
    print(f"Updated {output_file}")
    lang_file = languages.write_dashboard_languages(LANGUAGES)
    print(f"Updated {lang_file}")
    write_dashboard_config(CONFIG)


def parse_days(spec):
    return {int(d) for d in spec.replace(" ", "").split(",") if d}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Update dashboard progress")
    parser.add_argument("--days", type=str, default=None,
                        help="comma-separated list, e.g. 1,2")
    args = parser.parse_args()
    data = scan_progress(parse_days(args.days) if args.days else None)
    update_dashboard_data(data)
