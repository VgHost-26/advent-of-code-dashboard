// Generic AoC C++ runner (see scripts/benchmark.py). Built together with the day's
// solution.cpp via:
//   g++ -O2 -std=c++17 -I cpp -DDAY_SOLUTION='"dayNN/solution.cpp"' \
//       -DDAY_INPUT='"inputs/dayNN.txt"' cpp/harness.cpp -o cpp_dayNN
//
// Normal:  cpp_dayNN [--input PATH]           -> one line per part
// Bench:   cpp_dayNN --bench [--input PATH] [--runs N] -> one JSON line:
//   {"answers": {"1": "...", "2": "..."},
//    "timings": {"1": [<ms>...], "2": [<ms>...]}}
//
// Sample debugging lives in the solution file: paste the sample into its
// AOC_EXAMPLE const (see template.cpp) and run the binary with no args.

#ifndef DAY_SOLUTION
#define DAY_SOLUTION "template.cpp"
#endif

#ifndef DAY_INPUT
#define DAY_INPUT "input.txt"
#endif

#include DAY_SOLUTION

#ifndef AOC_EXAMPLE // solution may define it; empty = use the real input
#define AOC_EXAMPLE ""
#endif

#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <ios>
#include <sstream>
#include <string>
#include <vector>

using namespace std;

static string read_file(const string &path) {
	ifstream file(path, ios::binary);
	if (!file.is_open()) {
		fprintf(stderr, "Could not open file %s\n", path.c_str());
		exit(1);
	}
	ostringstream buffer;
	buffer << file.rdbuf();
	return buffer.str();
}

static string answer_str(const string &v) { return v; }

template <typename T>
static string answer_str(const T &v) {
	return to_string(v);
}

static void print_json(const vector<string> &order,
					   const vector<string> &answers,
					   const vector<vector<double>> &timings) {
	printf("{\"answers\": {");
	for (size_t i = 0; i < order.size(); ++i) {
		printf("\"%s\": \"%s\"%s", order[i].c_str(),
					answers[i].c_str(), i + 1 < order.size() ? ", " : "");
	}
	printf("}, \"timings\": {");
	for (size_t i = 0; i < order.size(); ++i) {
		printf("\"%s\": [", order[i].c_str());
		const auto &runs = timings[i];
		for (size_t j = 0; j < runs.size(); ++j) {
			printf("%.6f%s", runs[j], j + 1 < runs.size() ? ", " : "");
		}
		printf("]%s", i + 1 < order.size() ? ", " : "");
	}
	printf("}}\n");
}

int main(int argc, char *argv[]) {
	if (AOC_EXAMPLE[0] != '\0' && argc == 1) {
		// Sample debug (F5): answers computed from the pasted sample.
		printf("Solving with pasted example\n");
		Parsed parsed = parse(AOC_EXAMPLE);
		printf("Part 1: %s\n", answer_str(part1(parsed)).c_str());
		printf("Part 2: %s\n", answer_str(part2(parsed)).c_str());
		return 0;
	}

	string inputFlag = DAY_INPUT;
	bool benchMode = false;
	int runs = 10;

	for (int i = 1; i < argc; ++i) {
		string arg = argv[i];
		if (arg == "--bench") {
			benchMode = true;
		} else if (arg.rfind("--input=", 0) == 0) {
			inputFlag = arg.substr(8);
		} else if (arg == "--input" && i + 1 < argc) {
			inputFlag = argv[++i];
		} else if (arg.rfind("--runs=", 0) == 0) {
			runs = atoi(arg.substr(7).c_str());
		} else if (arg == "--runs" && i + 1 < argc) {
			runs = atoi(argv[++i]);
		} else if (!arg.empty() && arg[0] == '-') {
			// ignore unknown flags
		} else {
			inputFlag = arg;
		}
	}

	string data = read_file(inputFlag);
	Parsed parsed = parse(data);

	if (!benchMode) {
		printf("Solving with input from %s\n", inputFlag.c_str());
		printf("Part 1: %s\n", answer_str(part1(parsed)).c_str());
		printf("Part 2: %s\n", answer_str(part2(parsed)).c_str());
		return 0;
	}

	vector<string> order;
	vector<string> answers;
	vector<vector<double>> timings;

	auto measure = [&](const char *label, auto fn) {
		order.emplace_back(label);
		answers.push_back(answer_str(fn()));  // untimed warmup
		vector<double> ms;
		ms.reserve(static_cast<size_t>(runs));
		for (int i = 0; i < runs; ++i) {
			auto start = chrono::steady_clock::now();
			auto result = fn();
			auto ns = chrono::duration_cast<chrono::nanoseconds>(
						  chrono::steady_clock::now() - start)
						  .count();
			ms.push_back(static_cast<double>(ns) / 1e6);
		}
		timings.push_back(move(ms));
	};

	measure("1", [&parsed]() { return part1(parsed); });
	measure("2", [&parsed]() { return part2(parsed); });

	print_json(order, answers, timings);
	return 0;
}
