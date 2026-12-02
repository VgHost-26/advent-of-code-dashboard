"""AoC template CLI — one entry point for everything the automations need.

Universal canonical entrypoint; no Bash/Git hook required:
    python scripts/aoc.py ...        Linux/macOS/Windows/PowerShell
    python scripts\\aoc.py ...       Windows
    python3 scripts/aoc.py ...       if python3 exists
    aoc ... / ./aoc ...              thin wrappers (aoc, aoc.cmd, aoc.ps1)

    aoc init                         interactive setup wizard
    aoc day 3 [Lang]                 scaffold a day (input + language templates)
    aoc lang list|add <ids>          inspect / enable language packs
    aoc progress [--days 1,2] [--changed]  update dashboard progress + stars
    aoc bench [--days 1] [--langs go]  cross-language benchmarks
    aoc push [msg] [--no-progress]   aoc progress + stage-all + commit + push
    aoc status                       terminal progress overview

Config lives in aoc.json (year, total_days, languages, default_language,
commit_prefix, ...). Python 3.10+; `requests`; `git` on PATH for push/changed.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime

import languages

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
CONFIG_FILE = os.path.join(ROOT_DIR, "aoc.json")
ENV_FILE = os.path.join(ROOT_DIR, ".env")
DASHBOARD_DIR = os.path.join(ROOT_DIR, "dashboard")

# No hardcoded year: current calendar year; aoc.json / `aoc init --year` overrides.
DEFAULT_YEAR = datetime.now().year
DEFAULT_TOTAL_DAYS = 12

DEFAULT_CONFIG = {
    "year": DEFAULT_YEAR,
    "total_days": DEFAULT_TOTAL_DAYS,
    "languages": [],  # empty = pick at `aoc init`; packs live in scripts/language_packs
    "default_language": None,  # None = scaffold every language
    "commit_prefix": "wip:",
    "skip_bench_on_wip": True,
}

DEPLOY_WORKFLOW = """\
name: Deploy dashboard to GitHub Pages

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: true

jobs:
  deploy:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - uses: pnpm/action-setup@v4
        with:
          working-directory: dashboard
      - name: Build dashboard
        working-directory: dashboard
        run: pnpm install --frozen-lockfile && pnpm build
      - uses: actions/configure-pages@v5
      - uses: actions/upload-pages-artifact@v3
        with:
          path: dashboard/dist
      - id: deployment
        uses: actions/deploy-pages@v4
"""


def _read_json(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def load_config():
    config = dict(DEFAULT_CONFIG)
    config.update(_read_json(CONFIG_FILE))
    return config


CONFIG = load_config()


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def git(*args):
    return subprocess.run(
        ["git", *args],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=False,
    )


def run_script(script, args):
    r = subprocess.run(
        [sys.executable, os.path.join(SCRIPTS_DIR, script), *args],
        cwd=ROOT_DIR,
        shell=False,
    )
    return r.returncode


def parse_days(spec):
    return {int(d) for d in spec.replace(" ", "").split(",") if d}


def _read_env_file():
    """Minimal .env reader for `aoc init` (AOC_SESSION/AOC_YEAR, no secrets logged)."""
    values = {}
    if not os.path.exists(ENV_FILE):
        return values
    with open(ENV_FILE, encoding="utf-8") as f:
        for line in f.read().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                values[k.strip()] = v.strip()
    return values


def write_env_file(session, year):
    lines = []
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, encoding="utf-8") as f:
            lines = [
                l.rstrip("\r\n") for l in f.read().splitlines()
                if not l.strip().startswith(("AOC_SESSION=", "AOC_YEAR="))
            ]
    lines.append(f"AOC_SESSION={session}")
    # Year is canonical in aoc.json ("year"); optional .env AOC_YEAR can override.
    with open(ENV_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def read_footer_urls():
    data_file = os.path.join(DASHBOARD_DIR, "src", "lib", "data.ts")
    if not os.path.exists(data_file):
        return data_file, None
    with open(data_file, encoding="utf-8") as f:
        return data_file, f.read()


def patch_data_ts(username, repo):
    """Header byline (`aoc init --username`): patch AUTHOR_NAME + AUTHOR_URL.

    These feed ONLY the header. Footer author (DASHBOARD_AUTHOR_* = VgHost-26)
    is independent and never patched here. `repo` (GitHub Pages repo name) is
    handled separately by patch_vite_base / patch_package_homepage.
    """
    if not username and not repo:
        return
    data_file, src = read_footer_urls()
    if not src:
        return
    if username:
        # Match the neutral placeholders shipped in dashboard/src/lib/data.ts.
        src = src.replace('AUTHOR_NAME = "your-name"',
                          f'AUTHOR_NAME = "{username}"')
        src = src.replace('AUTHOR_URL = "https://github.com"',
                          f'AUTHOR_URL = "https://github.com/{username}"')
    with open(data_file, "w", encoding="utf-8", newline="\n") as f:
        f.write(src)


def patch_package_homepage(username, repo):
    """Point dashboard package.json `homepage` at GitHub Pages (gh-pages)."""
    pkg_file = os.path.join(DASHBOARD_DIR, "package.json")
    if not os.path.exists(pkg_file):
        return
    try:
        with open(pkg_file, encoding="utf-8") as f:
            pkg = json.load(f)
    except (json.JSONDecodeError, OSError):
        return
    base = f"https://{username or 'your-username'}.github.io"
    pkg["homepage"] = f"{base}/{repo}" if repo else base
    with open(pkg_file, "w", encoding="utf-8", newline="\n") as f:
        json.dump(pkg, f, indent=2)
        f.write("\n")


def patch_vite_base(repo):
    if not repo or not os.path.exists(os.path.join(DASHBOARD_DIR, "vite.config.js")):
        return
    vite_file = os.path.join(DASHBOARD_DIR, "vite.config.js")
    with open(vite_file, encoding="utf-8") as f:
        src = f.read()
    src = re.sub(r"base: '/[^']*'", f"base: '/{repo}/'", src)
    with open(vite_file, "w", encoding="utf-8", newline="\n") as f:
        f.write(src)


# --------------------------------------------------------------------------
# init wizard
# --------------------------------------------------------------------------

def validate_session(session, year):
    """Returns (ok, message) — tries a real input fetch."""
    import requests
    url = f"https://adventofcode.com/{year}/day/1/input"
    headers = {"User-Agent": "aoc-template-cli"}
    try:
        r = requests.get(url, cookies={"session": session},
                         headers=headers, timeout=30)
    except requests.RequestException as e:
        return False, f"network error — check your connection ({e.__class__.__name__})"
    if r.status_code == 200 and "Please don't repeatedly" not in r.text:
        return True, "cookie valid — input fetch works"
    if r.status_code == 404:
        return False, "invalid cookie (AoC rejected the session)"
    return False, f"unexpected response {r.status_code} (cookie may still be fine; use --skip-validate to accept)"


def _parse_language_list(text):
    """'all' or a comma/space separated list of language ids."""
    text = text.strip().lower()
    if text in ("all", "*"):
        return list(languages.LANGUAGES)
    return [x for x in text.replace(" ", ",").split(",") if x]


def _prompt_languages(args):
    """Languages to enable; installs only the selected packs."""
    valid = languages.lang_ids()
    default = (
        args.languages
        or ",".join(CONFIG.get("languages") or languages.DEFAULT_LANGUAGES)
    )
    if args.languages:
        selected = _parse_language_list(args.languages)
        bad = [l for l in selected if l not in valid]
        if bad:
            print(f"Unknown language(s): {', '.join(bad)} — "
                  f"valid: {', '.join(valid)}")
            raise SystemExit(2)
        return selected
    if args.yes:
        return list(CONFIG.get("languages") or languages.DEFAULT_LANGUAGES)

    while True:
        val = input(
            f"[2/6] Languages to enable (comma list or 'all')\n"
            f"       [{' '.join(valid)}]\n"
            f"       default: {default}: "
        ).strip()
        selected = _parse_language_list(val) if val else _parse_language_list(default)
        bad = [l for l in selected if l not in valid]
        if selected and not bad:
            return selected
        print(f"       not one of: {', '.join(valid)}")


def _prompt_default_language(args, enabled):
    """Default scaffolding language among the enabled ones (None = all)."""
    valid = tuple(enabled) + ("all",)
    default = args.language or CONFIG.get("default_language") or "all"
    if default not in valid:
        default = "all"
    if args.yes or (args.language and args.language in valid):
        return None if default == "all" else default
    while True:
        val = input(f"[3/6] Default language for `aoc day <n>` "
                    f"({'/'.join(valid)}) [{default}]: ").strip().lower()
        if val in valid:
            return None if val == "all" else val
        if not val:
            return None if default == "all" else default
        print(f"       not one of: {', '.join(valid)}")


def _save_languages(enabled):
    """Persist the enabled language list and install/materialize packs."""
    config = dict(CONFIG)
    config["languages"] = enabled
    with open(CONFIG_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(config, f, indent=2)
        f.write("\n")
    languages.ensure_installed(enabled)
    languages.write_dashboard_languages(enabled)
    CONFIG["languages"] = enabled


def cmd_init(args):
    import getpass

    print("Advent of Code template setup")
    print("=" * 40)

    # username: default from git config
    username = args.username or git("config", "user.name").stdout.strip()
    if not args.yes:
        prompt = f"[1/6] Your name/GitHub username [{username or '?'}]: "
        val = input(prompt).strip()
        username = val or username

    enabled = _prompt_languages(args)
    default_language = _prompt_default_language(args, enabled)

    # repo name: default from folder name
    default_repo = args.repo or os.path.basename(ROOT_DIR).split(" (")[0].strip()
    repo = default_repo
    ghpages = args.gh_pages if args.gh_pages is not None else False
    if args.gh_pages is None and not args.yes:
        val = input(f"[4/6] Deploy dashboard to GitHub Pages? [y/N]: ").strip()
        ghpages = val.lower() in ("y", "yes")
    if ghpages and not args.yes:
        val = input(f"[5/6] Repo name for pages base [{default_repo}]: ").strip()
        repo = val or default_repo

    # session cookie with validation loop
    session = args.session or _read_env_file().get("AOC_SESSION", "")
    if not session and not args.yes:
        year = args.year or CONFIG["year"]
        while not session:
            session = getpass.getpass(
                f"[6/6] AoC session cookie\n"
                f"       (browser devtools -> application -> cookies -> "
                f"adventofcode.com -> 'session')\n       > "
            ).strip()
            if args.skip_validate:
                break
            if session:
                ok, msg = validate_session(session, year)
                print(f"       {msg}")
                if not ok:
                    session = ""

    # year override for any event year (no hardcoded year)
    year = args.year or CONFIG["year"]
    config = dict(CONFIG)
    config["year"] = year
    config["languages"] = enabled
    config["default_language"] = default_language
    config["total_days"] = args.total_days if args.total_days is not None else config.get(
        "total_days", DEFAULT_CONFIG["total_days"]
    )
    with open(CONFIG_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(config, f, indent=2)
        f.write("\n")
    print(f"  wrote {CONFIG_FILE} (languages: {', '.join(enabled)}; "
          f"default: {default_language or 'all'})")
    installed = languages.ensure_installed(enabled)
    if installed:
        print(f"  installed language packs: {', '.join(enabled)}")
    languages.write_dashboard_languages(enabled)

    if session:
        write_env_file(session, year)
        print(f"  wrote .env (AOC_SESSION)")
    elif not os.path.exists(ENV_FILE):
        write_env_file("", year)
        print("  wrote empty .env (add AOC_SESSION later)")

    patch_data_ts(username, repo)
    if username:
        print(f"  dashboard header -> {username} (footer author unchanged)")

    if ghpages:
        patch_vite_base(repo)
        patch_package_homepage(username, repo)
        wf = os.path.join(ROOT_DIR, ".github", "workflows")
        os.makedirs(wf, exist_ok=True)
        with open(os.path.join(wf, "deploy.yml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(DEPLOY_WORKFLOW)
        print(f"  GH-pages: workflow .github/workflows/deploy.yml + base /{repo}/")

    # No Git hook is installed; run `aoc progress` / `aoc push` explicitly.
    print("Done! Next steps:")
    print("  aoc day 1                         # scaffold + fetch input")
    print("  aoc progress                      # refresh dashboard + stars")
    print("  cd dashboard && pnpm install && pnpm dev")
    print("  # native Windows can use aoc.cmd / aoc.ps1, or python scripts\\aoc.py")


# --------------------------------------------------------------------------
# subcommands
# --------------------------------------------------------------------------

def cmd_day(args):
    lang = args.language
    enabled = CONFIG.get("languages") or []
    if lang is None:
        lang = CONFIG.get("default_language")  # None = scaffold every language
    if lang and lang != "all":
        lang = lang.lower()
        if lang not in languages.LANGUAGES:
            print(f"Unknown language '{lang}' — valid: "
                  f"{', '.join(languages.LANGUAGES)} (or 'all')")
            return 2
        if lang not in enabled:
            print(f"Language '{lang}' is not enabled — "
                  f"run `aoc lang add {lang}` (or ./aoc / aoc.cmd / aoc.ps1)")
            return 2
        print(f"({lang} only — set default_language: \"all\" in aoc.json to "
              f"scaffold every language.)", flush=True)
        cli = ["--languages", lang]
    else:
        cli = []
    return run_script("scaffold.py", [str(args.day), *cli])


def changed_days():
    """Day numbers touched by the latest commit, for enabled languages."""
    r = git("diff-tree", "--root", "--no-commit-id", "--name-only", "-r", "HEAD")
    if r.returncode != 0:
        return set()
    enabled = set(CONFIG.get("languages") or [])
    days = set()
    for path in r.stdout.splitlines():
        parts = path.replace("\\", "/").split("/")
        if len(parts) < 3 or parts[0] not in enabled:
            continue
        m = re.fullmatch(r"[Dd]ay0*(\d+)", parts[1])
        if m:
            days.add(int(m.group(1)))
    return days


def cmd_progress(args):
    cli = []
    days = set()
    if args.days:
        days |= parse_days(args.days)
    if args.changed:
        days |= changed_days()
        if not args.days and not days:
            return 0  # nothing relevant in the latest commit
    if days:
        cli += ["--days", ",".join(str(d) for d in sorted(days))]
    return run_script("update_progress.py", cli)


def cmd_lang(args):
    if args.lang_cmd == "list":
        enabled = CONFIG.get("languages") or []
        print(f"{'language':<12} {'ext':<5} {'enabled':<8} installed")
        print("-" * 36)
        for lang in languages.lang_ids():
            meta = languages.LANGUAGES[lang]
            print(f"{lang:<12} {meta['ext']:<5} "
                  f"{'yes' if lang in enabled else '-':<8} "
                  f"{'yes' if languages.is_installed(lang) else '-'}")
        return 0

    # lang add <id> [<id> ...]
    if not args.langs:
        print("usage: aoc lang add <language> [...]  (or aoc lang list; ./aoc / aoc.cmd / aoc.ps1)")
        return 2
    bad = [l for l in args.langs if l not in languages.LANGUAGES]
    if bad:
        print(f"Unknown language(s): {', '.join(bad)} — "
              f"valid: {', '.join(languages.LANGUAGES)}")
        return 2
    enabled = list(CONFIG.get("languages") or [])
    added = [l for l in args.langs if l not in enabled]
    enabled = [l for l in languages.lang_ids() if l in enabled or l in args.langs]
    _save_languages(enabled)
    if added:
        print(f"Enabled + installed: {', '.join(added)}")
        print(f"Scaffold a day with: aoc day <n> {added[0]}")
    else:
        print(f"Already enabled: {', '.join(args.langs)}")
    return 0


def cmd_bench(args):
    parts = [os.path.join(SCRIPTS_DIR, "benchmark.py")]
    if args.days:
        parts += ["--days", ",".join(str(d) for d in sorted(parse_days(args.days)))]
    if args.langs:
        parts += ["--langs", args.langs]
    if args.runs is not None:
        parts += ["--runs", str(args.runs)]
    return subprocess.run(
        [sys.executable, *parts], cwd=ROOT_DIR, shell=False
    ).returncode


def cmd_push(args):
    # No git hook: refresh generated progress/stars BEFORE staging, unless
    # `--no-progress`. `aoc progress` itself is non-destructive to stars.
    if not args.no_progress:
        rc = cmd_progress(argparse.Namespace(days=None, changed=False))
        if rc:
            return rc

    prefix = CONFIG.get("commit_prefix", "wip:")
    msg = " ".join(args.msg) if args.msg else "wip"
    if prefix and not msg.startswith(f"{prefix} "):
        msg = f"{prefix} {msg}"
    r = git("add", "-A")
    if r.returncode:
        print(r.stderr)
        return 1
    r = git("commit", "-m", msg)
    if r.returncode != 0:
        print("nothing to commit" if "nothing to" in r.stdout + r.stderr else r.stderr)
        if "nothing to" in (r.stdout + r.stderr):
            return 0
        return 1
    r = git("push")
    if r.returncode != 0:
        print(r.stderr)
        return 1
    return 0


def cmd_status(args):
    prog_file = os.path.join(DASHBOARD_DIR, "src", "data", "progress.json")
    stars_file = os.path.join(DASHBOARD_DIR, "src", "data", "stars.json")
    prog = _read_json(prog_file)
    stars = _read_json(stars_file)

    enabled = CONFIG.get("languages") or []
    labels = [languages.LANGUAGES[lang]["label"] for lang in enabled]
    header = (f"{'day':>4}  {'status':<12} "
              + " ".join(f"{lab:<4}" for lab in labels) + " stars")
    print(header)
    print("-" * len(header))
    total = 0
    for day in range(1, CONFIG["total_days"] + 1):
        entry = prog.get(str(day), {})
        sols = entry.get("solutions", {})
        marks = [
            "x" if sols.get(lang, {}).get("completed")
            else ("~" if lang in entry.get("languages", []) else ".")
            for lang in enabled
        ]
        star_count = int(stars.get(str(day), {}).get("stars", 0) or 0)
        total += star_count
        print(f"{day:>4}  {entry.get('status', 'not_started'):<12} "
              + " ".join(f"{mark:<4}" for mark in marks)
              + f"  {'*' * star_count}")
    print(f"\ntotal stars: {total}")
    return 0


# --------------------------------------------------------------------------
# CLI wiring
# --------------------------------------------------------------------------

def build_parser():
    p = argparse.ArgumentParser(prog="aoc", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    ini = sub.add_parser("init", help="interactive setup wizard")
    ini.add_argument("--username")
    ini.add_argument("--session")
    ini.add_argument("--repo")
    ini.add_argument("--language", help="default scaffolding language (id/all)")
    ini.add_argument("--languages", help="comma list of languages to enable (or 'all')")
    ini.add_argument("--year", type=int)
    ini.add_argument("--total-days", dest="total_days", type=int)
    ini.add_argument("--gh-pages", dest="gh_pages", action="store_true", default=None)
    ini.add_argument("--no-gh-pages", dest="gh_pages", action="store_false")
    ini.add_argument("--skip-validate", action="store_true")
    ini.add_argument("-y", "--yes", action="store_true")
    ini.set_defaults(fn=cmd_init)

    d = sub.add_parser("day", help="scaffold a new day (input + starter files)")
    d.add_argument("day", type=int)
    d.add_argument("language", nargs="?", default=None,
                   help="single language to scaffold (default: aoc.json default_language, or all)")
    d.set_defaults(fn=cmd_day)

    pr = sub.add_parser("progress", help="update dashboard progress")
    pr.add_argument("--days", default=None)
    pr.add_argument("--changed", action="store_true",
                    help="only days touched by the latest commit")
    pr.set_defaults(fn=cmd_progress)

    lg = sub.add_parser("lang", help="list or add languages")
    lgsub = lg.add_subparsers(dest="lang_cmd", required=True)
    lgl = lgsub.add_parser("list", help="show available/enabled/installed")
    lgl.set_defaults(fn=cmd_lang)
    lga = lgsub.add_parser("add", help="install + enable language pack(s)")
    lga.add_argument("langs", nargs="*")
    lga.set_defaults(fn=cmd_lang)

    b = sub.add_parser("bench", help="run benchmarks")
    b.add_argument("--days", default=None)
    b.add_argument("--langs", default=None)
    b.add_argument("--runs", type=int, default=None)
    b.set_defaults(fn=cmd_bench)

    pu = sub.add_parser("push", help="aoc progress + stage-all + commit + push")
    pu.add_argument("msg", nargs="*")
    pu.add_argument("--no-progress", action="store_true",
                    help="skip `aoc progress` before staging")
    pu.set_defaults(fn=cmd_push)

    st = sub.add_parser("status", help="progress overview")
    st.set_defaults(fn=cmd_status)
    return p


def main():
    args = build_parser().parse_args()
    # Enabled language packs must exist at the repo root; idempotent no-op
    # when they are already installed (e.g. after a fresh `git clone`).
    languages.ensure_installed(languages.enabled_languages(CONFIG))
    return args.fn(args) or 0


if __name__ == "__main__":
    raise SystemExit(main())
