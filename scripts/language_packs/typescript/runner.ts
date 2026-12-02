// Generic AoC TypeScript runner (see scripts/benchmark.py). Used by each day via:
//   import { runCli } from "../runner.ts";
//
// Normal:  node dayNN/solution.ts [--input PATH] -> one line per part
// Bench:   node dayNN/solution.ts --bench [--input PATH] [--runs N]
//          -> one JSON line:
//   {"answers": {"1": "...", "2": "..."},
//    "timings": {"1": [<ms>...], "2": [<ms>...]}}

import * as fs from "node:fs";
import * as path from "node:path";

function resolvePath(p: string): string {
  if (fs.existsSync(p)) return p;
  const alt = path.join("..", "..", p); // run from lang/dayNN
  if (fs.existsSync(alt)) return alt;
  return p;
}

export function runCli<T>(
  parse: (data: string) => T,
  parts: Record<string, ((parsed: T) => unknown) | null>,
  defaultInput: string,
  example: string | null,
): void {
  const args = process.argv.slice(2);
  let bench = false;
  let input = defaultInput;
  let runs = 10;

  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (arg === "--bench") bench = true;
    else if (arg.startsWith("--input=")) input = arg.slice(8);
    else if (arg === "--input" && i + 1 < args.length) input = args[++i];
    else if (arg.startsWith("--runs=")) runs = parseInt(arg.slice(7), 10);
    else if (arg === "--runs" && i + 1 < args.length) runs = parseInt(args[++i], 10);
    else if (!arg.startsWith("-")) input = arg;
  }

  let data: string;
  let source: string;
  if (example != null) {
    data = example;
    source = "<inline example>";
  } else {
    source = resolvePath(input);
    data = fs.readFileSync(source, "utf8");
  }

  const parsed = parse(data);

  if (!bench) {
    console.log(`Solving with input from ${source}`);
    for (const [label, fn] of Object.entries(parts)) {
      if (fn == null) continue;
      console.log(`Part ${label}: ${fn(parsed)}`);
    }
    return;
  }

  const answers: Record<string, string> = {};
  const timings: Record<string, number[]> = {};
  for (const [label, fn] of Object.entries(parts)) {
    if (fn == null) continue;
    let result = fn(parsed); // untimed warmup
    const ms: number[] = [];
    for (let i = 0; i < runs; i++) {
      const t0 = process.hrtime.bigint();
      result = fn(parsed);
      ms.push(Number(process.hrtime.bigint() - t0) / 1e6);
    }
    answers[label] = String(result);
    timings[label] = ms.map((v) => Number(v.toFixed(6)));
  }
  console.log(JSON.stringify({ answers, timings }));
}
