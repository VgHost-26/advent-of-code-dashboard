// AoC solution template -- parts as pure functions; the generic runner is
// java/AocRunner.java (compiled together with this file).
//
// % unsolved

// Input: the day's real input file by default. To test on the task's
// sample, paste it between the quotes (use \n for newlines) into `example`
// below -- flip back to null before benchmarking (cross-language benchs
// verify answers, so a stale sample shows up as a mismatch).
//   example = "12\n34\n";

import java.util.Arrays;
import java.util.List;

class Solution {
    static String example = null;

    static List<String> parse(String data) {
        // TODO: adjust based on input type
        return Arrays.asList(data.split("\n", -1));
    }

    // % start
    static long part1(List<String> p) {
        // TODO: solve part 1
        return 0;
    }
    // % end

    // % start
    static long part2(List<String> p) {
        // TODO: solve part 2
        return 0;
    }
    // % end

    public static void main(String[] args) {
        AocRunner.run(args, "inputs/{DAY2}.txt", example,
                Solution::parse, Solution::part1, Solution::part2);
    }
}
