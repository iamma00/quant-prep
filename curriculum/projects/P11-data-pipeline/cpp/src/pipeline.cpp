#include "datapipe/pipeline.hpp"

#include <algorithm>
#include <charconv>
#include <cctype>
#include <fstream>
#include <iomanip>
#include <map>
#include <optional>
#include <sstream>
#include <stdexcept>
#include <string_view>
#include <system_error>

namespace datapipe {
namespace {

std::string trim(std::string_view value) {
    std::size_t begin = 0;
    while (begin < value.size() && std::isspace(static_cast<unsigned char>(value[begin])) != 0) {
        ++begin;
    }
    std::size_t end = value.size();
    while (end > begin && std::isspace(static_cast<unsigned char>(value[end - 1])) != 0) {
        --end;
    }
    return std::string(value.substr(begin, end - begin));
}

std::vector<std::string> split_row(const std::string& line) {
    std::vector<std::string> fields;
    std::size_t start = 0;
    while (true) {
        const std::size_t comma = line.find(',', start);
        if (comma == std::string::npos) {
            fields.push_back(trim(line.substr(start)));
            break;
        }
        fields.push_back(trim(line.substr(start, comma - start)));
        start = comma + 1;
    }
    return fields;
}

std::optional<std::int64_t> parse_int(const std::string& value) {
    if (value.empty() || value.front() == '+') {
        return std::nullopt;
    }
    std::int64_t parsed = 0;
    const char* begin = value.data();
    const char* end = value.data() + value.size();
    const auto result = std::from_chars(begin, end, parsed);
    if (result.ec != std::errc{} || result.ptr != end) {
        return std::nullopt;
    }
    return parsed;
}

std::string join_symbols(const std::vector<std::string>& symbols) {
    std::string out = "[";
    for (std::size_t index = 0; index < symbols.size(); ++index) {
        if (index != 0) {
            out.push_back(',');
        }
        out.push_back('"');
        out += symbols[index];
        out.push_back('"');
    }
    out.push_back(']');
    return out;
}

}  // namespace

void Bar::add(const Tick& tick) {
    if (trade_count == 0) {
        open_e4 = tick.price_e4;
        high_e4 = tick.price_e4;
        low_e4 = tick.price_e4;
    } else {
        high_e4 = std::max(high_e4, tick.price_e4);
        low_e4 = std::min(low_e4, tick.price_e4);
    }
    close_e4 = tick.price_e4;
    volume += tick.qty;
    notional_e4 += tick.price_e4 * tick.qty;
    ++trade_count;
}

std::int64_t Bar::vwap_e4() const {
    if (volume <= 0) {
        return 0;
    }
    return (notional_e4 + volume / 2) / volume;
}

std::int64_t Result::duplicate_count() const {
    const auto duplicate = reason_counts.find("DUPLICATE");
    const auto conflict = reason_counts.find("DUPLICATE_CONFLICT");
    return (duplicate == reason_counts.end() ? 0 : duplicate->second) +
           (conflict == reason_counts.end() ? 0 : conflict->second);
}

Result run_pipeline(const std::string& text, const Config& config) {
    Result result;
    std::map<std::string, std::vector<std::string>> seen_payloads;
    bool header_seen = false;
    std::size_t line_no = 0;

    std::istringstream stream(text);
    std::string raw;
    while (std::getline(stream, raw)) {
        ++line_no;
        if (!raw.empty() && raw.back() == '\r') {
            raw.pop_back();
        }
        const std::string trimmed = trim(raw);
        if (trimmed.empty() || trimmed.front() == '#') {
            continue;
        }
        if (!header_seen && trimmed == kHeader) {
            header_seen = true;
            continue;
        }
        header_seen = true;
        ++result.input_rows;

        const std::vector<std::string> fields = split_row(raw);
        const std::string event_id = fields.empty() ? "" : fields[0];
        auto reject = [&](const std::string& id, const std::string& reason) {
            result.quarantine.push_back(Quarantine{line_no, id.empty() ? "-" : id, reason});
            ++result.reason_counts[reason];
        };

        if (fields.size() != 8) {
            reject(event_id, "MALFORMED_ROW");
            continue;
        }
        if (event_id.empty()) {
            reject("", "BAD_EVENT_ID");
            continue;
        }

        const auto previous = seen_payloads.find(event_id);
        if (previous != seen_payloads.end()) {
            reject(event_id, previous->second == fields ? "DUPLICATE" : "DUPLICATE_CONFLICT");
            continue;
        }
        seen_payloads.emplace(event_id, fields);

        const auto event_time_ms = parse_int(fields[1]);
        const auto ingest_time_ms = parse_int(fields[2]);
        if (!event_time_ms || !ingest_time_ms || *event_time_ms < 0 || *ingest_time_ms < 0) {
            reject(event_id, "BAD_TIMESTAMP");
            continue;
        }
        if (*event_time_ms > *ingest_time_ms + config.max_skew_ms) {
            reject(event_id, "EVENT_AFTER_INGEST");
            continue;
        }

        const std::string symbol = fields[3];
        if (std::find(config.symbols.begin(), config.symbols.end(), symbol) == config.symbols.end()) {
            reject(event_id, "UNKNOWN_SYMBOL");
            continue;
        }

        const auto price_e4 = parse_int(fields[4]);
        if (!price_e4 || *price_e4 <= 0) {
            reject(event_id, "BAD_PRICE");
            continue;
        }

        const auto qty = parse_int(fields[5]);
        if (!qty || *qty <= 0) {
            reject(event_id, "BAD_QTY");
            continue;
        }

        const std::string side = fields[6];
        if (side != "B" && side != "S") {
            reject(event_id, "BAD_SIDE");
            continue;
        }

        const std::string venue = fields[7];
        if (venue.empty()) {
            reject(event_id, "BAD_VENUE");
            continue;
        }

        if (result.max_event_time_ms != 0 &&
            *event_time_ms < result.max_event_time_ms - config.lateness_ms) {
            reject(event_id, "LATE_EVENT");
            continue;
        }

        result.ticks.push_back(Tick{event_id, *event_time_ms, *ingest_time_ms, symbol, *price_e4, *qty,
                                    side, venue});
        result.max_event_time_ms = std::max(result.max_event_time_ms, *event_time_ms);
    }

    std::sort(result.ticks.begin(), result.ticks.end(), [](const Tick& left, const Tick& right) {
        if (left.event_time_ms != right.event_time_ms) {
            return left.event_time_ms < right.event_time_ms;
        }
        return left.event_id < right.event_id;
    });

    std::map<std::pair<std::string, std::int64_t>, Bar> bars;
    for (const Tick& tick : result.ticks) {
        const std::int64_t start = (tick.event_time_ms / config.bar_ms) * config.bar_ms;
        const auto key = std::make_pair(tick.symbol, start);
        auto [position, inserted] = bars.try_emplace(key);
        if (inserted) {
            position->second.symbol = tick.symbol;
            position->second.bar_start_ms = start;
        }
        position->second.add(tick);
    }
    result.bars.reserve(bars.size());
    for (auto& [key, bar] : bars) {
        (void)key;
        result.bars.push_back(bar);
    }
    return result;
}

Result run_file(const std::string& path, const Config& config) {
    std::ifstream input(path, std::ios::binary);
    if (!input) {
        throw std::runtime_error("cannot open " + path);
    }
    std::ostringstream buffer;
    buffer << input.rdbuf();
    return run_pipeline(buffer.str(), config);
}

std::string render_ticks(const Result& result) {
    std::ostringstream out;
    out << kHeader << '\n';
    for (const Tick& tick : result.ticks) {
        out << tick.event_id << ',' << tick.event_time_ms << ',' << tick.ingest_time_ms << ','
            << tick.symbol << ',' << tick.price_e4 << ',' << tick.qty << ',' << tick.side << ','
            << tick.venue << '\n';
    }
    return out.str();
}

std::string render_bars(const Result& result) {
    std::ostringstream out;
    out << kBarsHeader << '\n';
    for (const Bar& bar : result.bars) {
        out << bar.symbol << ',' << bar.bar_start_ms << ',' << bar.open_e4 << ',' << bar.high_e4
            << ',' << bar.low_e4 << ',' << bar.close_e4 << ',' << bar.volume << ','
            << bar.notional_e4 << ',' << bar.vwap_e4() << ',' << bar.trade_count << '\n';
    }
    return out.str();
}

std::string render_quarantine(const Result& result) {
    std::ostringstream out;
    out << kQuarantineHeader << '\n';
    for (const Quarantine& item : result.quarantine) {
        out << item.line_no << ',' << item.event_id << ',' << item.reason << '\n';
    }
    return out.str();
}

std::string render_manifest(const Result& result, const Config& config) {
    const std::string ticks_text = render_ticks(result);
    const std::string bars_text = render_bars(result);
    const std::string quarantine_text = render_quarantine(result);
    std::ostringstream out;
    out << "{\"bar_ms\":" << config.bar_ms << ",\"counts\":{\"accepted\":" << result.ticks.size()
        << ",\"bars\":" << result.bars.size() << ",\"duplicates\":" << result.duplicate_count()
        << ",\"input\":" << result.input_rows << ",\"quarantined\":" << result.quarantine.size()
        << "},\"hashes\":{\"bars_fnv1a64\":\"" << fingerprint(bars_text)
        << "\",\"quarantine_fnv1a64\":\"" << fingerprint(quarantine_text)
        << "\",\"ticks_fnv1a64\":\"" << fingerprint(ticks_text) << "\"},\"lateness_ms\":"
        << config.lateness_ms << ",\"max_event_time_ms\":" << result.max_event_time_ms
        << ",\"max_skew_ms\":" << config.max_skew_ms << ",\"symbols\":" << join_symbols(config.symbols)
        << '}';
    return out.str();
}

std::string render_bundle(const Result& result, const Config& config) {
    return "TICKS\n" + render_ticks(result) + "BARS\n" + render_bars(result) + "QUARANTINE\n" +
           render_quarantine(result) + "MANIFEST\n" + render_manifest(result, config) + "\nEND\n";
}

std::vector<std::string> check_invariants(const Result& result, const Config& config) {
    std::vector<std::string> errors;
    if (result.input_rows != static_cast<std::int64_t>(result.ticks.size()) +
                                 static_cast<std::int64_t>(result.quarantine.size())) {
        errors.push_back("row conservation failed");
    }

    std::vector<std::string> ids;
    ids.reserve(result.ticks.size());
    for (const Tick& tick : result.ticks) {
        ids.push_back(tick.event_id);
    }
    std::sort(ids.begin(), ids.end());
    if (std::adjacent_find(ids.begin(), ids.end()) != ids.end()) {
        errors.push_back("duplicate event_id in accepted ticks");
    }

    for (std::size_t index = 1; index < result.ticks.size(); ++index) {
        const Tick& previous = result.ticks[index - 1];
        const Tick& current = result.ticks[index];
        if (current.event_time_ms < previous.event_time_ms ||
            (current.event_time_ms == previous.event_time_ms && current.event_id < previous.event_id)) {
            errors.push_back("accepted ticks are not sorted");
            break;
        }
    }

    std::int64_t accepted_volume = 0;
    for (const Tick& tick : result.ticks) {
        accepted_volume += tick.qty;
        if (tick.event_time_ms > result.max_event_time_ms) {
            errors.push_back("max_event_time_ms is below an accepted event");
        }
    }
    std::int64_t bar_volume = 0;
    std::int64_t bar_trades = 0;
    for (const Bar& bar : result.bars) {
        bar_volume += bar.volume;
        bar_trades += bar.trade_count;
        if (bar.trade_count <= 0 || bar.volume <= 0) {
            errors.push_back("empty bar");
            continue;
        }
        const std::int64_t low = std::min(bar.open_e4, bar.close_e4);
        const std::int64_t high = std::max(bar.open_e4, bar.close_e4);
        if (bar.low_e4 > low || high > bar.high_e4) {
            errors.push_back("OHLC ordering broken");
        }
        if (bar.vwap_e4() != (bar.notional_e4 + bar.volume / 2) / bar.volume) {
            errors.push_back("VWAP mismatch");
        }
        if (bar.bar_start_ms % config.bar_ms != 0) {
            errors.push_back("bar start is not aligned");
        }
    }
    if (bar_volume != accepted_volume) {
        errors.push_back("bar volume does not equal accepted tick volume");
    }
    if (bar_trades != static_cast<std::int64_t>(result.ticks.size())) {
        errors.push_back("bar trade_count does not equal accepted tick count");
    }
    for (const Quarantine& item : result.quarantine) {
        if (item.reason.empty()) {
            errors.push_back("quarantine row has no reason");
        }
    }
    return errors;
}

std::uint64_t fnv1a64(const std::string& data, std::uint64_t seed) {
    std::uint64_t value = seed;
    for (const unsigned char byte : data) {
        value ^= byte;
        value *= kFnvPrime;
    }
    return value;
}

std::string fingerprint(const std::string& data) {
    std::ostringstream out;
    out << std::hex << std::setw(16) << std::setfill('0') << fnv1a64(data);
    return out.str();
}

std::string generate_csv(int rows, std::uint64_t seed) {
    std::ostringstream out;
    out << kHeader << '\n';
    std::uint64_t state = seed;
    const std::int64_t base = 1'700'000'040'000;
    const std::vector<std::string> symbols = {"BTCUSD", "ETHUSD", "SOLUSD"};
    std::string previous;

    auto rand = [&]() -> std::uint64_t {
        state = state * 6364136223846793005ULL + 1442695040888963407ULL;
        return state >> 33;
    };

    for (int index = 0; index < rows; ++index) {
        std::ostringstream event_id;
        event_id << 'g' << std::setw(8) << std::setfill('0') << index;
        std::int64_t event_time = base + static_cast<std::int64_t>(index) * 10;
        if (index != 0 && index % 193 == 0) {
            event_time -= 20'000;
        }
        const std::string& symbol = symbols[rand() % symbols.size()];
        const std::int64_t price = 1'000'000 + static_cast<std::int64_t>(rand() % 5000) * 10;
        const std::int64_t qty = 1 + static_cast<std::int64_t>(rand() % 100);
        const std::string side = rand() % 2 == 0 ? "B" : "S";
        std::ostringstream row;
        row << event_id.str() << ',' << event_time << ',' << event_time + 5 << ',' << symbol << ','
            << price << ',' << qty << ',' << side << ",XASE";
        previous = row.str();
        out << previous << '\n';
        if (index != 0 && index % 97 == 0) {
            out << previous << '\n';
        }
    }
    return out.str();
}

}  // namespace datapipe
