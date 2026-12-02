"""Central language registry: metadata for every supported AoC language.

Every consumer (scaffold, progress, benchmark, CLI, dashboard data) reads
language metadata from here, so adding a language means:

  1. add a pack under scripts/language_packs/<id>/ (template + runner)
  2. add one entry to LANGUAGES below

Unselected languages never appear at the repo root: packs are only copied
into place by ensure_installed() for languages enabled in aoc.json.
"""

import json
import os
import shutil
from datetime import datetime

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPTS_DIR)
PACKS_DIR = os.path.join(SCRIPTS_DIR, "language_packs")
CONFIG_FILE = os.path.join(ROOT_DIR, "aoc.json")
DASHBOARD_LANG_FILE = os.path.join(
    ROOT_DIR, "dashboard", "src", "data", "languages.json"
)

# Defaults for events without explicit config. No hardcoded year: fall back to
# the current calendar year; aoc.json / `aoc init --year` overrides.
DEFAULT_YEAR = datetime.now().year
DEFAULT_TOTAL_DAYS = 12

# Common pattern: partN( ... ) where the body starts with `{` (or `=> {`).
# Call sites like `return part1(parsed);` are rejected because after the
# closing paren comes `;`, not `{`.
PART_SIG = r"\bpart{part}\s*\("

LANGUAGES = {
    "python": {
        "label": "py",
        "ext": "py",
        "comment": "#",
        "highlight": "python",
        "stub": "python",  # AST-based detection
        "part_sig": r"\bdef part{part}\s*\(",
        "toolchain": (),
        "bench": "python",
        "install": {
            "template.py": "python/template.py",
            "common.py": "python/common.py",
        },
    },
    "go": {
        "label": "go",
        "ext": "go",
        "comment": "//",
        "highlight": "go",
        "stub": "brace",
        "part_sig": PART_SIG,
        "toolchain": ("go",),
        "bench": "go",
        "install": {
            "template.go": "go/template.go",
            "runner.go": "runner.go",
            "utils.go": "utils.go",
            "go.mod": "go.mod",
        },
    },
    "cpp": {
        "label": "c++",
        "ext": "cpp",
        "comment": "//",
        "highlight": "cpp",
        "stub": "brace",
        "part_sig": PART_SIG,
        "toolchain": ("g++",),
        "bench": "cpp",
        "install": {
            "template.cpp": "cpp/template.cpp",
            "harness.cpp": "cpp/harness.cpp",
        },
    },
    "java": {
        "label": "java",
        "ext": "java",
        "comment": "//",
        "highlight": "java",
        "stub": "brace",
        "part_sig": PART_SIG,
        "toolchain": ("javac", "java"),
        "bench": "java",
        "install": {
            "template.java": "java/template.java",
            "AocRunner.java": "java/AocRunner.java",
        },
    },
    "javascript": {
        "label": "js",
        "ext": "js",
        "comment": "//",
        "highlight": "javascript",
        "stub": "brace",
        "part_sig": PART_SIG,
        "toolchain": ("node",),
        "bench": "javascript",
        "install": {
            "template.js": "javascript/template.js",
            "runner.js": "javascript/runner.js",
        },
    },
    "typescript": {
        "label": "ts",
        "ext": "ts",
        "comment": "//",
        "highlight": "typescript",
        "stub": "brace",
        "part_sig": PART_SIG,
        "toolchain": ("node",),
        "bench": "typescript",
        "install": {
            "template.ts": "typescript/template.ts",
            "runner.ts": "typescript/runner.ts",
        },
    },
    "csharp": {
        "label": "c#",
        "ext": "cs",
        "comment": "//",
        "highlight": "csharp",
        "stub": "brace",
        "part_sig": PART_SIG,
        "toolchain": ("dotnet",),
        "bench": "csharp",
        "install": {
            "template.cs": "csharp/template.cs",
            "AocRunner.cs": "csharp/AocRunner.cs",
        },
    },
    "rust": {
        "label": "rs",
        "ext": "rs",
        "comment": "//",
        "highlight": "rust",
        "stub": "brace",
        "part_sig": PART_SIG,
        "toolchain": ("rustc",),
        "bench": "rust",
        "install": {
            "template.rs": "rust/template.rs",
            "runner.rs": "rust/runner.rs",
        },
    },
    "php": {
        "label": "php",
        "ext": "php",
        "comment": "//",
        "highlight": "php",
        "stub": "brace",
        "part_sig": PART_SIG,
        "toolchain": ("php",),
        "bench": "php",
        "install": {
            "template.php": "php/template.php",
            "runner.php": "php/runner.php",
        },
    },
    "kotlin": {
        "label": "kt",
        "ext": "kt",
        "comment": "//",
        "highlight": "kotlin",
        "stub": "brace",
        "part_sig": PART_SIG,
        "toolchain": ("kotlinc", "java"),
        "bench": "kotlin",
        "install": {
            "template.kt": "kotlin/template.kt",
            "AocRunner.kt": "kotlin/AocRunner.kt",
        },
    },
}

DEFAULT_LANGUAGES = ["python", "go", "cpp"]


def lang_ids():
    """All supported language ids, in registry order."""
    return list(LANGUAGES)


def get(lang):
    try:
        return LANGUAGES[lang]
    except KeyError:
        raise KeyError(
            f"unknown language '{lang}' — valid: {', '.join(LANGUAGES)}"
        ) from None


def solution_filename(lang):
    return f"solution.{get(lang)['ext']}"


def template_filename(lang):
    return f"template.{get(lang)['ext']}"


def load_config():
    """aoc.json merged over defaults (year/total_days/languages/...)."""
    config = {
        "year": DEFAULT_YEAR,
        "total_days": DEFAULT_TOTAL_DAYS,
        "languages": list(DEFAULT_LANGUAGES),
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, encoding="utf-8") as f:
                config.update(json.load(f))
        except (json.JSONDecodeError, OSError):
            pass
    return config


def enabled_languages(config=None):
    """Languages enabled in aoc.json (unknown ids dropped)."""
    config = config or load_config()
    return [l for l in config.get("languages", []) if l in LANGUAGES]


def ensure_installed(langs, verbose=False):
    """Copy pack files for `langs` into the repo (never overwriting).

    Idempotent: existing files are left untouched, so user edits to the
    installed template/runner win over the pack copy.
    """
    installed = []
    for lang in langs:
        if lang not in LANGUAGES:
            continue
        pack = os.path.join(PACKS_DIR, lang)
        for src_rel, dst_rel in LANGUAGES[lang]["install"].items():
            src = os.path.join(pack, src_rel)
            dst = os.path.join(ROOT_DIR, dst_rel)
            if not os.path.exists(src):
                if verbose:
                    print(f"warning: pack file missing: {src}")
                continue
            if os.path.exists(dst):
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            installed.append(dst_rel)
            if verbose:
                print(f"  installed {dst_rel}")
    return installed


def is_installed(lang):
    """True when the language's template exists at the repo root."""
    meta = LANGUAGES.get(lang)
    if not meta:
        return False
    return os.path.exists(os.path.join(ROOT_DIR, lang, template_filename(lang)))


def write_dashboard_languages(langs=None):
    """Write dashboard/src/data/languages.json for the enabled languages."""
    langs = langs or enabled_languages()
    entries = [
        {
            "id": lang,
            "label": LANGUAGES[lang]["label"],
            "ext": LANGUAGES[lang]["ext"],
            "highlight": LANGUAGES[lang]["highlight"],
            "filename": solution_filename(lang),
        }
        for lang in langs
        if lang in LANGUAGES
    ]
    os.makedirs(os.path.dirname(DASHBOARD_LANG_FILE), exist_ok=True)
    with open(DASHBOARD_LANG_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(entries, f, indent=2)
        f.write("\n")
    return DASHBOARD_LANG_FILE
