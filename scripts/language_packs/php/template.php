<?php
// AoC solution template -- parts as pure functions; the generic runner is
// php/runner.php.
//
// % unsolved

require __DIR__ . "/../runner.php";

// Input: the day's real input file by default. To test on the task's
// sample, paste it between the nowdoc quotes into `$example` below -- flip
// back to null before benchmarking (cross-language benchs verify answers,
// so a stale sample shows up as a mismatch).
// $example = <<<'EOT'
// 12
// 34
// EOT;
$example = null;

const INPUT = "inputs/{DAY2}.txt";

function parse(string $data): array
{
    // TODO: adjust based on input type
    return explode("\n", rtrim($data, "\n"));
}

// % start
function part1(array $p)
{
    // TODO: solve part 1
    return 0;
}
// % end

// % start
function part2(array $p)
{
    // TODO: solve part 2
    return 0;
}
// % end

aoc_run($argv, INPUT, $example, "parse", ["1" => "part1", "2" => "part2"]);
