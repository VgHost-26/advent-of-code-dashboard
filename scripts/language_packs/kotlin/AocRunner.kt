// Generic AoC Kotlin runner (see scripts/benchmark.py). Compiled together with the
// day's solution.kt:
//   kotlinc solution.kt AocRunner.kt -include-runtime -d out.jar
//
// Normal:  java -jar out.jar [--input PATH] -> one line per part
// Bench:   java -jar out.jar --bench [--input PATH] [--runs N]
//          -> one JSON line:
//   {"answers": {"1": "...", "2": "..."},
//    "timings": {"1": [<ms>...], "2": [<ms>...]}}

import java.nio.file.Files
import java.nio.file.Path

object AocRunner {
    fun <P> run(
        args: Array<String>,
        defaultInput: String,
        example: String?,
        parse: (String) -> P,
        part1: (P) -> Any?,
        part2: (P) -> Any?,
    ) {
        var bench = false
        var input = defaultInput
        var runs = 10

        var i = 0
        while (i < args.size) {
            val arg = args[i]
            when {
                arg == "--bench" -> bench = true
                arg.startsWith("--input=") -> input = arg.substring(8)
                arg == "--input" && i + 1 < args.size -> input = args[++i]
                arg.startsWith("--runs=") -> runs = arg.substring(7).toInt()
                arg == "--runs" && i + 1 < args.size -> runs = args[++i].toInt()
                !arg.startsWith("-") -> input = arg
            }
            i++
        }

        val data: String
        val source: String
        if (example != null) { // pasted sample wins over the input file
            data = example
            source = "<inline example>"
        } else {
            val path = resolve(input)
            data = try {
                Files.readString(path)
            } catch (e: Exception) {
                System.err.println("Could not open file $path")
                System.exit(1)
                return
            }
            source = path.toString()
        }

        val parsed = parse(data)

        if (!bench) {
            println("Solving with input from $source")
            println("Part 1: ${part1(parsed)}")
            println("Part 2: ${part2(parsed)}")
            return
        }

        val answers = StringBuilder()
        val timings = StringBuilder()
        val labels = arrayOf("1", "2")
        val parts = arrayOf<(P) -> Any?>(part1, part2)

        for (idx in labels.indices) {
            val fn = parts[idx]
            var result = fn(parsed) // untimed warmup
            val ms = StringBuilder()
            for (r in 0 until runs) {
                val t0 = System.nanoTime()
                result = fn(parsed)
                val elapsed = (System.nanoTime() - t0) / 1_000_000.0
                if (r > 0) ms.append(", ")
                ms.append(String.format(java.util.Locale.ROOT, "%.6f", elapsed))
            }
            if (idx > 0) {
                answers.append(", ")
                timings.append(", ")
            }
            answers.append("\"").append(labels[idx]).append("\": \"")
                .append(escape(result.toString())).append("\"")
            timings.append("\"").append(labels[idx]).append("\": [").append(ms).append("]")
        }

        println("{\"answers\": {$answers}, \"timings\": {$timings}}")
    }

    private fun resolve(path: String): Path {
        val p = Path.of(path)
        if (Files.exists(p)) return p
        val alt = Path.of("..", "..").resolve(path) // run from lang/dayNN
        if (Files.exists(alt)) return alt
        return p
    }

    private fun escape(s: String): String = s
        .replace("\\", "\\\\")
        .replace("\"", "\\\"")
        .replace("\n", "\\n")
        .replace("\r", "")
}
