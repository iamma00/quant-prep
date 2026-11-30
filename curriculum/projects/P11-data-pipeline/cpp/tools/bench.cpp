#include "datapipe/pipeline.hpp"

#include <algorithm>
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

int main(int argc, char** argv) {
    const std::string path = argc >= 2 ? argv[1] : "cases/01-clean.csv";
    const int iterations = argc >= 3 ? std::stoi(argv[2]) : 5;

    std::ifstream input(path, std::ios::binary);
    if (!input) {
        std::cerr << "cannot open " << path << "\n";
        return 66;
    }
    std::ostringstream buffer;
    buffer << input.rdbuf();
    const std::string text = buffer.str();

    const auto result = datapipe::run_pipeline(text);
    std::vector<double> timings;
    for (int index = 0; index < std::max(1, iterations); ++index) {
        const auto started = std::chrono::steady_clock::now();
        const auto current = datapipe::run_pipeline(text);
        const auto finished = std::chrono::steady_clock::now();
        const std::chrono::duration<double> elapsed = finished - started;
        timings.push_back(elapsed.count());
        if (!datapipe::check_invariants(current).empty()) {
            std::cerr << "invariant failure during benchmark\n";
            return 70;
        }
    }
    std::sort(timings.begin(), timings.end());
    const double median = timings[timings.size() / 2];
    std::cout << "input_rows=" << result.input_rows << " accepted=" << result.ticks.size()
              << " quarantined=" << result.quarantine.size() << " bars=" << result.bars.size()
              << " iterations=" << timings.size() << " median_seconds=" << median
              << " rows_per_second="
              << (median > 0.0 ? static_cast<std::int64_t>(result.input_rows / median) : 0)
              << " fingerprint=" << datapipe::fingerprint(datapipe::render_bundle(result)) << "\n";
    return 0;
}
