<?php
// Generic AoC PHP runner (see scripts/benchmark.py). Required by each solution via:
//   require __DIR__ . "/../runner.php";
//
// Normal:  php dayNN/solution.php [--input PATH] -> one line per part
// Bench:   php dayNN/solution.php --bench [--input PATH] [--runs N]
//          -> one JSON line:
//   {"answers": {"1": "...", "2": "..."},
//    "timings": {"1": [<ms>...], "2": [<ms>...]}}

function aoc_resolve(string $path): string
{
    if (is_file($path)) {
        return $path;
    }
    $alt = implode(DIRECTORY_SEPARATOR, ["..", "..", $path]); // run from lang/dayNN
    if (is_file($alt)) {
        return $alt;
    }
    return $path;
}

/**
 * @param callable(string): mixed $parse
 * @param array<string, callable(mixed): mixed> $parts
 */
function aoc_run(array $argv, string $defaultInput, ?string $example, callable $parse, array $parts): void
{
    $bench = false;
    $input = $defaultInput;
    $runs = 10;

    for ($i = 1; $i < count($argv); $i++) {
        $arg = $argv[$i];
        if ($arg === "--bench") {
            $bench = true;
        } elseif (str_starts_with($arg, "--input=")) {
            $input = substr($arg, 8);
        } elseif ($arg === "--input" && $i + 1 < count($argv)) {
            $input = $argv[++$i];
        } elseif (str_starts_with($arg, "--runs=")) {
            $runs = (int) substr($arg, 7);
        } elseif ($arg === "--runs" && $i + 1 < count($argv)) {
            $runs = (int) $argv[++$i];
        } elseif ($arg !== "" && $arg[0] !== "-") {
            $input = $arg;
        }
    }

    if ($example !== null) { // pasted sample wins over the input file
        $data = $example;
        $source = "<inline example>";
    } else {
        $source = aoc_resolve($input);
        $data = file_get_contents($source);
        if ($data === false) {
            fwrite(STDERR, "Could not open file {$source}\n");
            exit(1);
        }
    }

    $parsed = $parse($data);

    if (!$bench) {
        echo "Solving with input from {$source}\n";
        foreach ($parts as $label => $fn) {
            if ($fn === null) {
                continue;
            }
            echo "Part {$label}: " . $fn($parsed) . "\n";
        }
        return;
    }

    $answers = [];
    $timings = [];
    foreach ($parts as $label => $fn) {
        if ($fn === null) {
            continue;
        }
        $result = $fn($parsed); // untimed warmup
        $ms = [];
        for ($r = 0; $r < $runs; $r++) {
            $t0 = hrtime(true);
            $result = $fn($parsed);
            $ms[] = (hrtime(true) - $t0) / 1e6;
        }
        $answers[$label] = (string) $result;
        $timings[$label] = array_map(fn($v) => round($v, 6), $ms);
    }

    echo json_encode(["answers" => $answers, "timings" => $timings]) . "\n";
}
