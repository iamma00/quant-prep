#include "datapipe/pipeline.hpp"

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

namespace fs = std::filesystem;

namespace {

void write_file(const fs::path& path, const std::string& text) {
    if (!path.parent_path().empty()) {
        fs::create_directories(path.parent_path());
    }
    std::ofstream out(path, std::ios::binary);
    if (!out) {
        throw std::runtime_error("cannot write " + path.string());
    }
    out << text;
}

int usage() {
    std::cerr << "usage:\n"
              << "  p11_pipeline bundle <input.csv> [output.txt]\n"
              << "  p11_pipeline run <input.csv> <out-dir>\n"
              << "  p11_pipeline verify <input.csv>\n"
              << "  p11_pipeline bench <input.csv> [iterations]\n";
    return 64;
}

}  // namespace

int main(int argc, char** argv) {
    if (argc < 3) {
        return usage();
    }
    const std::string command = argv[1];
    const std::string input_path = argv[2];

    try {
        if (command == "bundle") {
            const auto result = datapipe::run_file(input_path);
            const auto errors = datapipe::check_invariants(result);
            if (!errors.empty()) {
                for (const auto& error : errors) {
                    std::cerr << "INVARIANT " << error << '\n';
                }
                return 70;
            }
            const std::string text = datapipe::render_bundle(result);
            if (argc >= 4) {
                write_file(argv[3], text);
            } else {
#ifdef _WIN32
                _setmode(_fileno(stdout), _O_BINARY);
#endif
                std::cout << text;
            }
            std::cerr << "input=" << result.input_rows << " accepted=" << result.ticks.size()
                      << " quarantined=" << result.quarantine.size() << " bars=" << result.bars.size()
                      << " fingerprint=" << datapipe::fingerprint(text) << '\n';
            return 0;
        }

        if (command == "run") {
            if (argc < 4) {
                return usage();
            }
            const auto result = datapipe::run_file(input_path);
            const auto errors = datapipe::check_invariants(result);
            if (!errors.empty()) {
                for (const auto& error : errors) {
                    std::cerr << "INVARIANT " << error << '\n';
                }
                return 70;
            }
            const fs::path out_dir = argv[3];
            write_file(out_dir / "ticks.csv", datapipe::render_ticks(result));
            write_file(out_dir / "bars.csv", datapipe::render_bars(result));
            write_file(out_dir / "quarantine.csv", datapipe::render_quarantine(result));
            write_file(out_dir / "manifest.json", datapipe::render_manifest(result) + "\n");
            write_file(out_dir / "bundle.txt", datapipe::render_bundle(result));
            std::cout << "wrote " << out_dir << " input=" << result.input_rows
                      << " accepted=" << result.ticks.size()
                      << " quarantined=" << result.quarantine.size() << " bars=" << result.bars.size()
                      << '\n';
            return 0;
        }

        if (command == "verify") {
            const auto result = datapipe::run_file(input_path);
            const auto errors = datapipe::check_invariants(result);
            if (!errors.empty()) {
                for (const auto& error : errors) {
                    std::cout << "ERROR " << error << '\n';
                }
                return 70;
            }
            std::cout << "OK input=" << result.input_rows << " accepted=" << result.ticks.size()
                      << " quarantined=" << result.quarantine.size() << " bars=" << result.bars.size()
                      << " fingerprint=" << datapipe::fingerprint(datapipe::render_bundle(result))
                      << '\n';
            return 0;
        }

        if (command == "bench") {
            const auto result = datapipe::run_file(input_path);
            const int iterations = argc >= 4 ? std::stoi(argv[3]) : 3;
            std::vector<double> timings;
            for (int index = 0; index < std::max(1, iterations); ++index) {
                const auto started = std::chrono::steady_clock::now();
                const auto current = datapipe::run_file(input_path);
                const auto finished = std::chrono::steady_clock::now();
                const std::chrono::duration<double> elapsed = finished - started;
                timings.push_back(elapsed.count());
                if (datapipe::check_invariants(current).size() != 0) {
                    std::cerr << "INVARIANT failure during benchmark\n";
                    return 70;
                }
            }
            std::sort(timings.begin(), timings.end());
            const double median = timings[timings.size() / 2];
            std::cout << "{\n"
                      << "  \"input_rows\": " << result.input_rows << ",\n"
                      << "  \"accepted\": " << result.ticks.size() << ",\n"
                      << "  \"quarantined\": " << result.quarantine.size() << ",\n"
                      << "  \"bars\": " << result.bars.size() << ",\n"
                      << "  \"iterations\": " << timings.size() << ",\n"
                      << "  \"median_seconds\": " << median << ",\n"
                      << "  \"rows_per_second\": "
                      << (median > 0.0 ? static_cast<std::int64_t>(result.input_rows / median) : 0)
                      << ",\n"
                      << "  \"fingerprint\": \""
                      << datapipe::fingerprint(datapipe::render_bundle(result)) << "\"\n"
                      << "}\n";
            return 0;
        }

        return usage();
    } catch (const std::exception& error) {
        std::cerr << "error: " << error.what() << '\n';
        return 66;
    }
}
