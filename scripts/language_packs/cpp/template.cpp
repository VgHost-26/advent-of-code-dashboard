// AoC solution template -- parts as pure functions; the generic runner is cpp/harness.cpp
//
// % unsolved

// Paste the task's sample into AOC_EXAMPLE (a raw string keeps the
// newlines), then run the binary with no args (F5) to get sample
// answers; leave "" for the real input. Any flag (--bench, --input, ...)
// always goes to the real input.
//   #define AOC_EXAMPLE R"(12
// 34
// 56)"
#define AOC_EXAMPLE ""

#include <string>
#include <vector>

using namespace std;

struct Parsed {  // TODO: problem data shape
	vector<string> lines;
};

Parsed parse(const string &data) {
	Parsed p;
	string line;
	for (char c : data) {
		if (c == '\n') {
			p.lines.push_back(line);
			line.clear();
		} else {
			line.push_back(c);
		}
	}
	if (!line.empty()) {
		p.lines.push_back(line);
	}
	return p;
}

long long part1(const Parsed &p) {
	// % start
	// TODO: solve part 1
	(void)p;
	// % end
	return 0;
}

long long part2(const Parsed &p) {
	// % start
	// TODO: solve part 2
	(void)p;
	// % end
	return 0;
}
