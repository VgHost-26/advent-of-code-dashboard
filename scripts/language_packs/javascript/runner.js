// Generic AoC JavaScript runner (see scripts/benchmark.py). Used by each day via:
//   const { runCli } = require("../runner.js");
//
// Normal:  node dayNN/solution.js [--input PATH] -> one line per part
// Bench:   node dayNN/solution.js --bench [--input PATH] [--runs N]
//          -> one JSON line:
//   {"answers": {"1": "...", "2": "..."},
//    "timings": {"1": [<ms>...], "2": [<ms>...]}}

"use strict";

const fs = require("fs");
const path = require("path");

function resolvePath(p) {
  if (fs.existsSync(p)) return p;
  const alt = path.join("..", "..", p); // run from lang/dayNN
  if (fs.existsSync(alt)) return alt;
  return p;
}

/**
 * @param {(data: string) => any} parse
 * @param {Record<string, ((parsed: any) => any) | null>} parts
 * @param {string} defaultInput
 * @param {string | null} example pasted sample, wins over defaultInput
 */
function runCli(parse, parts, defaultInput, example) {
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

  let data;
  let source;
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

  const answers = {};
  const timings = {};
  for (const [label, fn] of Object.entries(parts)) {
    if (fn == null) continue;
    let result = fn(parsed); // untimed warmup
    const ms = [];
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

module.exports = { runCli };
