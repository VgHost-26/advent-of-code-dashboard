// AoC solution template -- parts as pure functions; the generic runner is
// kotlin/AocRunner.kt (compiled together with this file).
//
// % unsolved

// Input: the day's real input file by default. To test on the task's
// sample, paste it between the triple quotes into `example` below -- flip
// back to null before benchmarking (cross-language benchs verify answers,
// so a stale sample shows up as a mismatch).
//   example = """
//   12
//   34
//   """
var example: String? = null

const val INPUT = "inputs/{DAY2}.txt"

typealias Parsed = List<String>

fun parse(data: String): Parsed {
    // TODO: adjust based on input type
    return data.lines()
}

// % start
fun part1(p: Parsed): Long {
    // TODO: solve part 1
    return 0L
}
// % end

// % start
fun part2(p: Parsed): Long {
    // TODO: solve part 2
    return 0L
}
// % end

fun main(args: Array<String>) {
    AocRunner.run(args, INPUT, example, ::parse, ::part1, ::part2)
}
