#pragma once

// P11 deterministic market-data pipeline.
//
// The Python implementation in python/datapipe is the readable reference.
// This C++23 implementation must produce byte-identical bundles, bar rows and
// FNV-1a manifests for the same input tape and policy.

#include <cstdint>
#include <map>
#include <string>
#include <utility>
#include <vector>

namespace datapipe {

inline constexpr std::uint64_t kFnvOffset = 14695981039346656037ULL;
inline constexpr std::uint64_t kFnvPrime = 1099511628211ULL;

inline constexpr const char* kHeader =
    "event_id,event_time_ms,ingest_time_ms,symbol,price_e4,qty,side,venue";
inline constexpr const char* kBarsHeader =
    "symbol,bar_start_ms,open_e4,high_e4,low_e4,close_e4,volume,notional_e4,vwap_e4,trade_count";
inline constexpr const char* kQuarantineHeader = "line_no,event_id,reason";

struct Config {
    std::int64_t bar_ms = 60'000;
    std::int64_t lateness_ms = 5'000;
    std::int64_t max_skew_ms = 1'000;
    std::vector<std::string> symbols = {"BTCUSD", "ETHUSD", "SOLUSD"};
};

struct Tick {
    std::string event_id;
    std::int64_t event_time_ms = 0;
    std::int64_t ingest_time_ms = 0;
    std::string symbol;
    std::int64_t price_e4 = 0;
    std::int64_t qty = 0;
    std::string side;
    std::string venue;
};

struct Quarantine {
    std::size_t line_no = 0;
    std::string event_id;
    std::string reason;
};

struct Bar {
    std::string symbol;
    std::int64_t bar_start_ms = 0;
    std::int64_t open_e4 = 0;
    std::int64_t high_e4 = 0;
    std::int64_t low_e4 = 0;
    std::int64_t close_e4 = 0;
    std::int64_t volume = 0;
    std::int64_t notional_e4 = 0;
    std::int64_t trade_count = 0;

    void add(const Tick& tick);
    [[nodiscard]] std::int64_t vwap_e4() const;
};

struct Result {
    std::vector<Tick> ticks;
    std::vector<Bar> bars;
    std::vector<Quarantine> quarantine;
    std::int64_t input_rows = 0;
    std::int64_t max_event_time_ms = 0;
    std::map<std::string, std::int64_t> reason_counts;

    [[nodiscard]] std::int64_t duplicate_count() const;
};

Result run_pipeline(const std::string& text, const Config& config = Config{});
Result run_file(const std::string& path, const Config& config = Config{});

std::string render_ticks(const Result& result);
std::string render_bars(const Result& result);
std::string render_quarantine(const Result& result);
std::string render_manifest(const Result& result, const Config& config = Config{});
std::string render_bundle(const Result& result, const Config& config = Config{});

std::vector<std::string> check_invariants(const Result& result, const Config& config = Config{});

std::uint64_t fnv1a64(const std::string& data, std::uint64_t seed = kFnvOffset);
std::string fingerprint(const std::string& data);
std::string generate_csv(int rows, std::uint64_t seed = 42);

}  // namespace datapipe
