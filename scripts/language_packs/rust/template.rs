// AoC solution template -- parts as pure functions; the generic runner is
// rust/runner.rs (compiled in via the #[path] module below).
//
// % unsolved

#[path = "../runner.rs"]
mod runner;

type Parsed = Vec<String>;

fn parse(data: &str) -> Parsed {
    // TODO: adjust based on input type
    data.lines().map(str::to_string).collect()
}

// % start
fn part1(_p: &Parsed) -> i64 {
    // TODO: solve part 1
    return 0;
}
// % end

// % start
fn part2(_p: &Parsed) -> i64 {
    // TODO: solve part 2
    return 0;
}
// % end

// Input: the day's real input file by default. To test on the task's
// sample, paste it between the double quotes (use \n for newlines) into
// `Some(...)` below -- flip back to None before benchmarking (cross-language
// benchs verify answers, so a stale sample shows up as a mismatch).
//   Some("12\n34\n")

fn main() {
    let args: Vec<String> = std::env::args().collect();
    runner::run(&args, "inputs/{DAY2}.txt", None, parse, part1, part2);
}
