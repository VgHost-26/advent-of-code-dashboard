# Advent of Code Dashboard (template)

Copy this folder → `aoc init` → solve days → `aoc progress`.  
Dashboard + Python automation, **no solutions included**, **no Git hook required**.

**Needs:** Python 3.10+ + `requests`, Node 22 + `pnpm`, `git` for `aoc push`.

**Command name:** `aoc` on Unix, `aoc.cmd`/`aoc.ps1` on Windows, or always `python scripts/aoc.py` (`python scripts\aoc.py` on Windows).

---

## Step-by-step setup

### Unix / macOS / WSL / Git Bash

```bash

# 1. Python
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

# 2. Dashboard
cd dashboard && pnpm install && cd ..

# 3. optional AoC cookie (never commit/share .env)
cp .env.template .env
# edit .env: AOC_SESSION=<your adventofcode.com session cookie>
# optional: AOC_YEAR=2026

# 4. initialize event
./aoc init
# or: python3 scripts/aoc.py init

# 5. scaffold + update
./aoc day 1
./aoc progress

# 6. view
cd dashboard && pnpm dev        # http://localhost:5173
```

### Native Windows — PowerShell

```powershell
# 1. Python
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# 2. Dashboard
Set-Location dashboard
pnpm install
Set-Location ..

# 3. optional AoC cookie (never commit/share .env)
Copy-Item .env.template .env
# edit .env: AOC_SESSION=<your adventofcode.com session cookie>

# 4. initialize event
.\aoc.ps1 init
# or: python scripts\aoc.py init

# 5. scaffold + update
.\aoc.ps1 day 1
.\aoc.ps1 progress

# 6. view
Set-Location dashboard
pnpm dev                       # http://localhost:5173
```

### Native Windows — CMD

Same steps with **`aoc.cmd`** instead of `aoc.ps1`:

```bat
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt

cd dashboard
pnpm install
cd ..

copy .env.template .env
:: edit .env: AOC_SESSION=...

aoc.cmd init
aoc.cmd day 1
aoc.cmd progress
cd dashboard && pnpm dev
```

**No wrapper?** `python scripts/aoc.py <command>` (Unix) / `python scripts\aoc.py <command>` (Windows). `python3`/`py -3` if that’s your Python command.

### `aoc init` notes

`aoc init` asks: username/GitHub username, language(s), default language, `AOC_SESSION`, optional GitHub Pages.  
Languages: `python go cpp java javascript typescript csharp rust php kotlin`, `all`, or comma list.  
`year` + `total_days` are **not** interactive: `aoc init --year 2026 --total-days 12`, or edit `aoc.json`.  
Non-interactive example: `aoc init -y --year 2026 --total-days 12 --languages python,rust --username you --session <cookie>`.  
`aoc init` reads existing `.env` `AOC_SESSION`, writes `aoc.json`, `.env`, installs `scripts/language_packs`, and patches dashboard. `.env` `AOC_SESSION` needs **your** cookie; **never commit/share `.env`**. No `aoc submit`.

---

## Commands

Same command after `aoc`, `./aoc`, `aoc.cmd`, `aoc.ps1`, or `python scripts/aoc.py`:

| Command | What it does |
|---|---|
| `aoc init` | one-time setup; year/total-days via `aoc.json`, `--year`, `--total-days` |
| `aoc day 4` | scaffold day 4 + input + starter |
| `aoc day 4 python` | append a Python starter |
| `aoc day 4 all` | scaffold every enabled language |
| `aoc progress` | update dashboard + auto stars |
| `aoc progress --days 3,5` | only selected days |
| `aoc progress --changed` | only latest commit’s changed days; manual, no hook |
| `aoc status` | terminal overview + total stars |
| `aoc lang list` | available/enabled/installed languages |
| `aoc lang add rust php` | enable + install language packs |
| `aoc bench` | optional cross-language benchmarks |
| `aoc bench --days 4 --langs go,python --runs 20` | benchmark subset |
| `aoc push "day 4 part 1"` | `aoc progress`, `git add -A`, `git commit`, `git push` |
| `aoc push "day 4 part 1" --no-progress` | push without refreshing progress |

### Unix examples

```bash
./aoc day 4
./aoc progress
./aoc status
./aoc lang add rust php
./aoc bench --days 4
./aoc push "day 4 part 1"
```

### Native Windows PowerShell examples

```powershell
.\aoc.ps1 day 4
.\aoc.ps1 progress
.\aoc.ps1 progress --days 3,5
.\aoc.ps1 status
.\aoc.ps1 lang list
.\aoc.ps1 lang add rust php
.\aoc.ps1 bench --days 4
.\aoc.ps1 push "day 4 part 1"
.\aoc.ps1 push "day 4 part 1" --no-progress
```

### Native Windows CMD examples

```bat
aoc.cmd day 4
aoc.cmd progress
aoc.cmd status
aoc.cmd lang list
aoc.cmd lang add rust php
aoc.cmd bench --days 4
aoc.cmd push "day 4 part 1"
aoc.cmd push "day 4 part 1" --no-progress
```

### Direct Python (any OS)

```bash
python scripts/aoc.py day 4
python scripts/aoc.py progress
python scripts/aoc.py status
```
```powershell
python scripts\aoc.py day 4
python scripts\aoc.py progress
python scripts\aoc.py status
```

Lower-level refresh: `python scripts/update_progress.py [--days 1,3,4]` (`python scripts\update_progress.py` on Windows).  
**No Git hook:** regular `git push` does not update stars; `aoc push` runs `aoc progress` first unless `--no-progress`. `git` needed only for `aoc push`/`--changed`.

---

## Dashboard

```bash
cd dashboard
pnpm dev       # http://localhost:5173
pnpm build     # tsc --noEmit + vite build → dist
pnpm lint
pnpm deploy    # optional gh-pages; `aoc init --gh-pages --repo …`
```

`aoc progress` writes `dashboard/src/data/`: `progress.json`, `stars.json`, `benchmarks.json`, `languages.json`, `config.json`. Run `aoc progress` after `aoc init`.

---

## Progress + auto stars

`aoc progress` scans `<lang>/dayNN/solution.*`, detects implemented `part1`/`part2`, ignores stubs/`% unsolved`, preserves manual data, only upgrades completion.  
With `AOC_SESSION`, `scripts/scraper.py` fetches **your** AoC day page transiently and scans the full page for **`Your puzzle answer was`**:

- **1 occurrence → 1 star**
- **2 occurrences → 2 stars**
- otherwise **0**

Answer text is outside `article.day-desc`. `stars.json` `{ "1": { "stars": 2 }, … }`; **only upgrades**, never reduces. `AOC_SESSION` required. **Puzzle text isn’t persisted**; `html`/`page_html` transient; puzzle inputs aren’t redistributed. `aoc status` shows totals.

---

## `aoc.json`

`year`, `total_days`, `languages`, `default_language`, `commit_prefix`, `skip_bench_on_wip`. No hardcoded event year in code. `.env.template` → `.env`; `AOC_SESSION`, optional `AOC_YEAR`. `.env`, `.venv`, `node_modules`, `inputs`, `dist`, caches aren’t shared. No `.git` shipped; `git init` fresh; nothing pushed.
