// Generic AoC Rust runner (see scripts/benchmark.py). Included by each solution via:
//   #[path = "../runner.rs"]
//   mod runner;
//
// Normal:  <bin> [--input PATH]           -> one line per part
// Bench:   <bin> --bench [--input PATH] [--runs N] -> one JSON line:
//   {"answers": {"1": "...", "2": "..."},
//    "timings": {"1": [<ms>...], "2": [<ms>...]}}

use std::time::Instant;

pub fn run<P, A1, A2>(
    args: &[String],
    default_input: &str,
    example: Option<&str>,
    parse: fn(&str) -> P,
    part1: fn(&P) -> A1,
    part2: fn(&P) -> A2,
) where
    A1: std::fmt::Display,
    A2: std::fmt::Display,
{
    let mut bench = false;
    let mut input = default_input.to_string();
    let mut runs: usize = 10;

    let mut i = 1; // args[0] is the binary itself
    while i < args.len() {
        let arg = &args[i];
        if arg == "--bench" {
            bench = true;
        } else if let Some(rest) = arg.strip_prefix("--input=") {
            input = rest.to_string();
        } else if arg == "--input" && i + 1 < args.len() {
            i += 1;
            input = args[i].clone();
        } else if let Some(rest) = arg.strip_prefix("--runs=") {
            runs = rest.parse().unwrap_or(runs);
        } else if arg == "--runs" && i + 1 < args.len() {
            i += 1;
            runs = args[i].parse().unwrap_or(runs);
        } else if !arg.starts_with('-') {
            input = arg.clone();
        }
        i += 1;
    }

    let (data, source) = match example {
        Some(sample) => (sample.to_string(), "<inline example>".to_string()),
        None => {
            let path = resolve(&input);
            match std::fs::read_to_string(&path) {
                Ok(text) => (text, path),
                Err(err) => {
                    eprintln!("Could not open file {}: {}", path, err);
                    std::process::exit(1);
                }
            }
        }
    };

    let parsed = parse(&data);

    if !bench {
        println!("Solving with input from {}", source);
        println!("Part 1: {}", part1(&parsed));
        println!("Part 2: {}", part2(&parsed));
        return;
    }

    let mut json = String::from("{\"answers\": {");
    let mut first = true;
    let mut parts_json = String::new();
    let mut timings_json = String::new();

    // Two monomorphized measurements (A1/A2 may differ), each: warmup + N runs.
    macro_rules! measure {
        ($label:expr, $run:expr) => {{
            let run = $run;
            run(); // untimed warmup
            let mut ms = String::new();
            let mut result = String::new();
            for r in 0..runs {
                let start = Instant::now();
                result = run();
                let elapsed = start.elapsed().as_secs_f64() * 1000.0;
                if r > 0 {
                    ms.push_str(", ");
                }
                ms.push_str(&format!("{:.6}", elapsed));
            }
            if !first {
                parts_json.push_str(", ");
                timings_json.push_str(", ");
            }
            first = false;
            parts_json.push_str(&format!(
                "\"{}\": \"{}\"",
                $label,
                escape(&result)
            ));
            timings_json.push_str(&format!("\"{}\": [{}]", $label, ms));
        }};
    }

    measure!("1", || part1(&parsed).to_string());
    measure!("2", || part2(&parsed).to_string());

    json.push_str(&parts_json);
    json.push_str("}, \"timings\": {");
    json.push_str(&timings_json);
    json.push_str("}}");
    println!("{}", json);
}

fn resolve(path: &str) -> String {
    if std::path::Path::new(path).exists() {
        return path.to_string();
    }
    let alt = std::path::Path::new("..")
        .join("..")
        .join(path); // run from lang/dayNN
    if alt.exists() {
        return alt.to_string_lossy().into_owned();
    }
    path.to_string()
}

fn escape(s: &str) -> String {
    s.replace('\\', "\\\\").replace('"', "\\\"").replace('\n', "\\n")
}
