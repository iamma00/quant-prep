#include "datapipe/pipeline.hpp"

#include <algorithm>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace fs = std::filesystem;

namespace {

int failures = 0;
int checks = 0;

void check(bool condition, const std::string& message) {
    ++checks;
    if (!condition) {
        ++failures;
        std::cerr << "FAIL " << message << "\n";
    }
}

std::string read_file(const fs::path& path) {
    std::ifstream input(path, std::ios::binary);
    std::ostringstream buffer;
    buffer << input.rdbuf();
    return buffer.str();
}

void test_cases(const fs::path& cases_dir, const fs::path& expected_dir) {
    if (!fs::exists(cases_dir)) {
        std::cerr << "FAIL cases directory not found: " << cases_dir << "\n";
        ++failures;
        return;
    }
    std::vector<fs::path> cases;
    for (const auto& entry : fs::directory_iterator(cases_dir)) {
        if (entry.path().extension() == ".csv") {
            cases.push_back(entry.path());
        }
    }
    std::sort(cases.begin(), cases.end());
    check(cases.size() >= 4, "at least four golden cases exist");

    for (const auto& path : cases) {
        const fs::path expected = expected_dir / (path.stem().string() + ".out");
        if (!fs::exists(expected)) {
            std::cerr << "FAIL missing expected output for " << path.filename().string() << "\n";
            ++failures;
            continue;
        }
        const auto result = datapipe::run_pipeline(read_file(path));
        const auto errors = datapipe::check_invariants(result);
        check(errors.empty(), "invariants hold for " + path.filename().string());
        const std::string actual = datapipe::render_bundle(result);
        const std::string wanted = read_file(expected);
        check(actual == wanted, "bundle matches expected for " + path.filename().string());
    }
}

void test_duplicates(const fs::path& cases_dir) {
    const std::string text = read_file(cases_dir / "02-duplicates.csv");
    const auto result = datapipe::run_pipeline(text);
    check(result.input_rows == 6, "duplicates: six input rows");
    check(result.ticks.size() == 3, "duplicates: three accepted ticks");
    check(result.quarantine.size() == 3, "duplicates: three quarantined rows");
    check(result.duplicate_count() == 3, "duplicates: three duplicate rows");
    check(result.reason_counts.at("DUPLICATE") == 1, "duplicates: one exact duplicate");
    check(result.reason_counts.at("DUPLICATE_CONFLICT") == 2, "duplicates: two conflicts");
}

void test_late_data(const fs::path& cases_dir) {
    const std::string text = read_file(cases_dir / "03-late.csv");
    const auto result = datapipe::run_pipeline(text);
    check(result.ticks.size() == 4, "late: four accepted ticks");
    check(result.quarantine.size() == 2, "late: two quarantined ticks");
    check(result.reason_counts.at("LATE_EVENT") == 2, "late: both reasons are LATE_EVENT");
    check(result.ticks.front().event_id == "e201", "late: output is sorted by event time");
    check(result.ticks.back().event_id == "e205", "late: latest event is last");
}

void test_invalid_data(const fs::path& cases_dir) {
    const std::string text = read_file(cases_dir / "04-invalid.csv");
    const auto result = datapipe::run_pipeline(text);
    check(result.input_rows == 12, "invalid: twelve input rows");
    check(result.ticks.size() == 3, "invalid: three accepted ticks");
    check(result.quarantine.size() == 9, "invalid: nine quarantined rows");
    check(result.reason_counts.at("MALFORMED_ROW") == 1, "invalid: malformed row");
    check(result.reason_counts.at("BAD_PRICE") == 1, "invalid: bad price");
    check(result.reason_counts.at("BAD_QTY") == 1, "invalid: bad quantity");
    check(result.reason_counts.at("UNKNOWN_SYMBOL") == 1, "invalid: unknown symbol");
    check(result.reason_counts.at("BAD_SIDE") == 1, "invalid: bad side");
    check(result.reason_counts.at("EVENT_AFTER_INGEST") == 1, "invalid: event after ingest");
    check(result.reason_counts.at("BAD_TIMESTAMP") == 1, "invalid: bad timestamp");
    check(result.reason_counts.at("BAD_VENUE") == 1, "invalid: bad venue");
}

void test_empty_tape() {
    const auto result = datapipe::run_pipeline(std::string(datapipe::kHeader) + "\n");
    check(result.input_rows == 0, "empty: zero input rows");
    check(result.ticks.empty(), "empty: no ticks");
    check(result.bars.empty(), "empty: no bars");
    check(result.quarantine.empty(), "empty: no quarantine");
    check(datapipe::check_invariants(result).empty(), "empty: invariants hold");
    const std::string bundle = datapipe::render_bundle(result);
    check(bundle.find("TICKS\n") == 0, "empty: bundle starts with TICKS");
    check(bundle.find("END\n") != std::string::npos, "empty: bundle ends with END");
}

void test_generator() {
    const std::string first = datapipe::generate_csv(200, 9);
    const std::string second = datapipe::generate_csv(200, 9);
    check(first == second, "generator: deterministic for a fixed seed");
    check(first != datapipe::generate_csv(200, 10), "generator: seed changes the tape");
    const auto result = datapipe::run_pipeline(first);
    check(datapipe::check_invariants(result).empty(), "generator: invariants hold");
    check(result.input_rows > 200, "generator: duplicates were injected");
    check(result.reason_counts.at("DUPLICATE") >= 2, "generator: duplicate rows detected");
}

void test_manifest_hashes(const fs::path& cases_dir) {
    const auto result = datapipe::run_pipeline(read_file(cases_dir / "01-clean.csv"));
    const std::string manifest = datapipe::render_manifest(result);
    check(manifest.find(datapipe::fingerprint(datapipe::render_ticks(result))) != std::string::npos,
          "manifest: ticks hash present");
    check(manifest.find(datapipe::fingerprint(datapipe::render_bars(result))) != std::string::npos,
          "manifest: bars hash present");
    check(datapipe::fnv1a64("") == datapipe::kFnvOffset, "fnv: empty input is the offset basis");
    check(datapipe::fingerprint("") == "cbf29ce484222325", "fnv: known empty fingerprint");
}

}  // namespace

int main(int argc, char** argv) {
    const fs::path cases_dir = argc >= 2 ? fs::path(argv[1]) : fs::path("cases");
    const fs::path expected_dir = argc >= 3 ? fs::path(argv[2]) : fs::path("expected");
    test_cases(cases_dir, expected_dir);
    test_duplicates(cases_dir);
    test_late_data(cases_dir);
    test_invalid_data(cases_dir);
    test_empty_tape();
    test_generator();
    test_manifest_hashes(cases_dir);
    std::cout << (failures == 0 ? "PASS" : "FAIL") << " checks=" << checks
              << " failures=" << failures << "\n";
    return failures == 0 ? 0 : 1;
}
