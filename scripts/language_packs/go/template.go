package main

// % unsolved

import (
	aoc "aoc"
	"fmt"
	"os"
	"strings"
)

type Parsed []string

func parse(data string) Parsed {
	// TODO: adjust based on input type
	return strings.Split(strings.TrimRight(data, "\n"), "\n")
}

// % start
func part1(p Parsed) int {
	// TODO: solve part 1
	_ = p
	return 0
}
// % end

// % start
func part2(p Parsed) int {
	// TODO: solve part 2
	_ = p
	return 0
}
// % end

// Paste the task's sample between the backticks, then run the binary with
// no args (F5) to get sample answers; leave empty for the real input.
// Any flag (--bench, --input, ...) always goes to the real input.
const example = ""

func main() {
	if example != "" && len(os.Args) == 1 {
		fmt.Println("Solving with pasted example")
		parsed := parse(example)
		fmt.Println("Part 1:", part1(parsed))
		fmt.Println("Part 2:", part2(parsed))
		return
	}
	aoc.RunDay(os.Args, "inputs/{DAY2}.txt", parse, part1, part2)
}
