# Advent of Code Dashboard

Terminal-style progress dashboard for [Advent of Code](https://adventofcode.com), year-agnostic.
React 19 + TypeScript + Vite + Tailwind v4, ASCII-drawn frames, AoC colors, Fira Code.

## Commands (pnpm)

```bash
pnpm dev        # dev server
pnpm build      # tsc --noEmit + vite build
pnpm lint       # eslint
pnpm typecheck  # tsc --noEmit
pnpm preview    # preview build
pnpm deploy     # gh-pages publish (predeploy runs build); homepage/base patched by `aoc init --gh-pages`
```

`base` (vite) defaults to `/`; set per repo / `aoc init --repo`. No hardcoded year.

## Data flow

Python automation at repo root feeds static JSON in `src/data/` (no backend; static hosting):

- `scripts/update_progress.py` (repo root) scans `<lang>/dayNN/solution.*`, infers completion,
  syncs stars (`AOC_SESSION` in `../.env`, optional), fetches **titles only** (puzzle text never persisted),
  and writes `src/data/progress.json`, `languages.json`, `config.json`. Run via `./aoc progress`.
- `src/data/stars.json` — `{ "1": { "stars": 2 } }`, 0/1/2 per day; **auto-synced only upgraded**
  when a session cookie is configured; manual edits preserved.
- `src/data/benchmarks.json` — `scripts/benchmark.py` output for the Stats tab.
- `src/data/config.json` — **generated**: `{ year, total_days, title, aoc_base }` from `aoc.json`.
  `src/lib/data.ts` reads `AOC_YEAR`, `TOTAL_DAYS`, `EVENT_TITLE`, `aocUrl()`, `AOC_HOME` from it
  (no hardcoded year; `TOTAL_DAYS` not fixed at 12).
- `src/data/languages.json` — generated enabled languages.

All JSON imported directly by the app.

## UI

Persistent side panel (detail right, calendar left; `?day=N` deep links; narrow → Sheet).
Day tile: title, `*` star (gold earned), language badges. Tabs: task / solutions (language switcher +
highlighted viewer + per-range dimming + copy) / stats. Keyboard `↑↓←→`, `esc`. Puzzle link uses `aocUrl(day)`.

## Theme

`phosphor` palette overridden with AoC colors (`#0f0f23` bg, `#00cc00` primary, `#ffff66` `--aoc-star`).
Font Fira Code. Components under `src/components/ui` + `src/components/ascii`.

## Template reset

Shipped seeds are empty: `progress.json` `{}`, `stars.json` `{}`, `benchmarks.json` `{}`, `languages.json` `[]`,
`config.json` `{year,total_days,…}`. Regenerate with `./aoc progress` after `./aoc init`. No `.git`, no `node_modules`, no personal data.
