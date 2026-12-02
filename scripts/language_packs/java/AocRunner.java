// Generic AoC Java runner (see scripts/benchmark.py). Compiled together with the
// day's solution.java:
//   javac -d .bench-build/java_dayNN java/dayNN/solution.java java/AocRunner.java
//
// Normal:  java -cp .bench-build/java_dayNN Solution [--input PATH]
//          -> one line per part
// Bench:   java -cp .bench-build/java_dayNN Solution --bench [--input PATH]
//          [--runs N] -> one JSON line:
//   {"answers": {"1": "...", "2": "..."},
//    "timings": {"1": [<ms>...], "2": [<ms>...]}}

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.function.Function;

public final class AocRunner {
    private AocRunner() {}

    public static <T> void run(String[] args, String defaultInput, String example,
            Function<String, T> parse, Function<T, ?> part1, Function<T, ?> part2) {
        boolean bench = false;
        String input = defaultInput;
        int runs = 10;

        for (int i = 0; i < args.length; i++) {
            String arg = args[i];
            if (arg.equals("--bench")) {
                bench = true;
            } else if (arg.startsWith("--input=")) {
                input = arg.substring(8);
            } else if (arg.equals("--input") && i + 1 < args.length) {
                input = args[++i];
            } else if (arg.startsWith("--runs=")) {
                runs = Integer.parseInt(arg.substring(7));
            } else if (arg.equals("--runs") && i + 1 < args.length) {
                runs = Integer.parseInt(args[++i]);
            } else if (!arg.startsWith("-")) {
                input = arg;
            }
        }

        String data;
        String source;
        if (example != null) { // pasted sample wins over the input file
            data = example;
            source = "<inline example>";
        } else {
            Path path = resolve(input);
            try {
                data = Files.readString(path);
            } catch (Exception e) {
                System.err.println("Could not open file " + path);
                System.exit(1);
                return;
            }
            source = path.toString();
        }

        T parsed = parse.apply(data);

        if (!bench) {
            System.out.println("Solving with input from " + source);
            System.out.println("Part 1: " + part1.apply(parsed));
            System.out.println("Part 2: " + part2.apply(parsed));
            return;
        }

        StringBuilder answers = new StringBuilder();
        StringBuilder timings = new StringBuilder();
        String[] labels = {"1", "2"};
        List<Function<T, ?>> parts = List.of(part1, part2);

        for (int i = 0; i < labels.length; i++) {
            Function<T, ?> fn = parts.get(i);
            Object reference = fn.apply(parsed); // untimed warmup
            StringBuilder ms = new StringBuilder();
            Object result = reference;
            for (int r = 0; r < runs; r++) {
                long t0 = System.nanoTime();
                result = fn.apply(parsed);
                double elapsed = (System.nanoTime() - t0) / 1_000_000.0;
                if (r > 0) {
                    ms.append(", ");
                }
                ms.append(String.format(java.util.Locale.ROOT, "%.6f", elapsed));
            }
            if (i > 0) {
                answers.append(", ");
                timings.append(", ");
            }
            answers.append("\"").append(labels[i]).append("\": \"")
                    .append(escape(String.valueOf(result))).append("\"");
            timings.append("\"").append(labels[i]).append("\": [")
                    .append(ms).append("]");
        }

        System.out.println("{\"answers\": {" + answers + "}, \"timings\": {"
                + timings + "}}");
    }

    private static Path resolve(String path) {
        Path p = Path.of(path);
        if (Files.exists(p)) {
            return p;
        }
        Path alt = Path.of("..", "..").resolve(path); // run from lang/dayNN
        if (Files.exists(alt)) {
            return alt;
        }
        return p;
    }

    private static String escape(String s) {
        return s.replace("\\", "\\\\").replace("\"", "\\\"")
                .replace("\n", "\\n").replace("\r", "");
    }
}
