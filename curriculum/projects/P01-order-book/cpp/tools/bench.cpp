#include "orderbook/engine.hpp"

#include <algorithm>
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace {
std::string read_file(const std::string& path) {
    std::ifstream input(path, std::ios::binary);
    std::ostringstream buffer;
    buffer << input.rdbuf();
    return buffer.str();
}

int count_events(const std::string& text) {
    std::istringstream input(text);
    std::string line;
    int events = 0;
    while (std::getline(input, line)) {
        if (line.empty() || line[0] == '#') {
            continue;
        }
        ++events;
    }
    return events;
}
}  // namespace

int main(int argc, char** argv) {
    if (argc != 2) {
        std::cerr << "usage: p01_bench <tape>\n";
        return 64;
    }
    const std::string tape = read_file(argv[1]);
    const int events = count_events(tape);

    std::vector<double> runs;
    std::uint64_t checksum = 0;
    for (int i = 0; i < 5; ++i) {
        const auto started = std::chrono::steady_clock::now();
        std::string error;
        const std::string output = orderbook::replay_text(tape, &error);
        const auto finished = std::chrono::steady_clock::now();
        if (!error.empty()) {
            std::cerr << "invariant failure: " << error << "\n";
            return 70;
        }
        const std::chrono::duration<double> elapsed = finished - started;
        runs.push_back(elapsed.count());
        checksum = orderbook::fnv1a64(output);
    }
    std::sort(runs.begin(), runs.end());
    const double median = runs[runs.size() / 2];
    std::cout << "events=" << events << "\n";
    std::cout << "median_seconds=" << median << "\n";
    std::cout << "events_per_second=" << (median > 0 ? static_cast<long long>(events / median) : 0) << "\n";
    std::cout << "output_checksum=" << std::hex << checksum << std::dec << "\n";
    return 0;
}
