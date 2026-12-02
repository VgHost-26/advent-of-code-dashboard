// AoC solution template -- parts as pure functions; the generic runner is
// typescript/runner.ts (node >= 22.6 runs .ts directly via type stripping).
//
// % unsolved

import { runCli } from "../runner.ts";

// Input: the day's real input file by default. To test on the task's
// sample, paste it between the backticks into `example` below -- flip back
// to null before benchmarking (cross-language benchs verify answers, so a
// stale sample shows up as a mismatch).
//   example = `
//   12
//   34
//   `;
let example: string | null = null;

const INPUT = "inputs/{DAY2}.txt";

type Parsed = string[];

function parse(data: string): Parsed {
  // TODO: adjust based on input type
  return data.split("\n");
}

// % start
function part1(p: Parsed): number {
  // TODO: solve part 1
  return 0;
}
// % end

// % start
function part2(p: Parsed): number {
  // TODO: solve part 2
  return 0;
}
// % end

const PARTS: Record<string, ((p: Parsed) => unknown) | null> = {
  "1": part1,
  "2": part2,
};

runCli(parse, PARTS, INPUT, example);
