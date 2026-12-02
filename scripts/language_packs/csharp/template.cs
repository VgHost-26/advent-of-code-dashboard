// AoC solution template -- parts as pure functions; the generic runner is
// csharp/AocRunner.cs (compiled together with this file).
//
// % unsolved

using System;
using System.Collections.Generic;

class Solution
{
    // Input: the day's real input file by default. To test on the task's
    // sample, paste it between the quotes (use \n for newlines) into
    // `example` below -- flip back to null before benchmarking.
    //   example = "12\n34\n";
    static string example = null;

    static List<string> parse(string data)
    {
        // TODO: adjust based on input type
        return new List<string>(data.Split('\n'));
    }

    // % start
    static long part1(List<string> p)
    {
        // TODO: solve part 1
        return 0;
    }
    // % end

    // % start
    static long part2(List<string> p)
    {
        // TODO: solve part 2
        return 0;
    }
    // % end

    static void Main(string[] args)
    {
        AocRunner.run(args, "inputs/{DAY2}.txt", example,
            parse, p => part1(p), p => part2(p));
    }
}
