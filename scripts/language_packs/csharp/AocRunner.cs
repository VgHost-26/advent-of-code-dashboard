// Generic AoC C# runner (see scripts/benchmark.py). Compiled together with the
// day's solution.cs via a generated csproj (see scripts/benchmark.py).
//
// Normal:  dotnet <build>/aoc.dll [--input PATH] -> one line per part
// Bench:   dotnet <build>/aoc.dll --bench [--input PATH] [--runs N]
//          -> one JSON line:
//   {"answers": {"1": "...", "2": "..."},
//    "timings": {"1": [<ms>...], "2": [<ms>...]}}

using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;

public static class AocRunner
{
    public static void run<T>(string[] args, string defaultInput, string example,
        Func<string, T> parse, Func<T, object> part1, Func<T, object> part2)
    {
        bool bench = false;
        string input = defaultInput;
        int runs = 10;

        for (int i = 0; i < args.Length; i++)
        {
            string arg = args[i];
            if (arg == "--bench") bench = true;
            else if (arg.StartsWith("--input=")) input = arg.Substring(8);
            else if (arg == "--input" && i + 1 < args.Length) input = args[++i];
            else if (arg.StartsWith("--runs=")) runs = int.Parse(arg.Substring(7));
            else if (arg == "--runs" && i + 1 < args.Length) runs = int.Parse(args[++i]);
            else if (!arg.StartsWith("-")) input = arg;
        }

        string data;
        string source;
        if (example != null) // pasted sample wins over the input file
        {
            data = example;
            source = "<inline example>";
        }
        else
        {
            source = Resolve(input);
            data = File.ReadAllText(source);
        }

        T parsed = parse(data);

        if (!bench)
        {
            Console.WriteLine($"Solving with input from {source}");
            Console.WriteLine($"Part 1: {part1(parsed)}");
            Console.WriteLine($"Part 2: {part2(parsed)}");
            return;
        }

        var answers = new StringBuilder();
        var timings = new StringBuilder();
        string[] labels = { "1", "2" };
        Func<T, object>[] parts = { part1, part2 };

        for (int i = 0; i < labels.Length; i++)
        {
            var fn = parts[i];
            object reference = fn(parsed); // untimed warmup
            var ms = new StringBuilder();
            object result = reference;
            for (int r = 0; r < runs; r++)
            {
                var sw = System.Diagnostics.Stopwatch.StartNew();
                result = fn(parsed);
                sw.Stop();
                if (r > 0) ms.Append(", ");
                ms.Append((sw.Elapsed.TotalMilliseconds).ToString("F6", CultureInfo.InvariantCulture));
            }
            if (i > 0)
            {
                answers.Append(", ");
                timings.Append(", ");
            }
            answers.Append("\"").Append(labels[i]).Append("\": \"")
                   .Append(Escape(Convert.ToString(result, CultureInfo.InvariantCulture))).Append("\"");
            timings.Append("\"").Append(labels[i]).Append("\": [").Append(ms).Append("]");
        }

        Console.WriteLine($"{{\"answers\": {{{answers}}}, \"timings\": {{{timings}}}}}");
    }

    private static string Resolve(string path)
    {
        if (File.Exists(path)) return path;
        string alt = Path.Combine("..", "..", path); // run from lang/dayNN
        if (File.Exists(alt)) return alt;
        return path;
    }

    private static string Escape(string s)
    {
        return s.Replace("\\", "\\\\").Replace("\"", "\\\"")
                .Replace("\n", "\\n").Replace("\r", "");
    }
}
