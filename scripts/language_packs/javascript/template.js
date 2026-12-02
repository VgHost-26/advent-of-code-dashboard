// AoC solution template -- parts as pure functions; the generic runner is
// javascript/runner.js.
//
// % unsolved

const { runCli } = require("../runner.js");

// Input: the day's real input file by default. To test on the task's
// sample, paste it between the backticks into `example` below -- flip back
// to null before benchmarking (cross-language benchs verify answers, so a
// stale sample shows up as a mismatch).
//   example = `
//   12
//   34
//   `;
let example = null;

const INPUT = "inputs/{DAY2}.txt";

function parse(data) {
  // TODO: adjust based on input type
  return data.split("\n");
}

// % start
function part1(p) {
  // TODO: solve part 1
  return 0;
}
// % end

// % start
function part2(p) {
  // TODO: solve part 2
  return 0;
}
// % end

const PARTS = { "1": part1, "2": part2 };

runCli(parse, PARTS, INPUT, example);
