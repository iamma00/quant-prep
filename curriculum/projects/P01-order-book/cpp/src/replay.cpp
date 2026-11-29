#include "orderbook/engine.hpp"

#include <algorithm>
#include <charconv>
#include <cctype>
#include <iomanip>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace orderbook {
namespace {

std::string_view trim(std::string_view value) {
    while (!value.empty() && std::isspace(static_cast<unsigned char>(value.front()))) {
        value.remove_prefix(1);
    }
    while (!value.empty() && std::isspace(static_cast<unsigned char>(value.back()))) {
        value.remove_suffix(1);
    }
    return value;
}

std::string upper(std::string_view value) {
    std::string out(value);
    std::transform(out.begin(), out.end(), out.begin(), [](unsigned char c) {
        return static_cast<char>(std::toupper(c));
    });
    return out;
}

std::vector<std::string_view> split(std::string_view line) {
    std::vector<std::string_view> fields;
    std::size_t start = 0;
    while (true) {
        const std::size_t comma = line.find(',', start);
        if (comma == std::string_view::npos) {
            fields.push_back(line.substr(start));
            break;
        }
        fields.push_back(line.substr(start, comma - start));
        start = comma + 1;
    }
    return fields;
}

bool parse_i64(std::string_view field, std::int64_t& out) {
    field = trim(field);
    if (field.empty()) {
        return false;
    }
    const char* begin = field.data();
    const char* end = begin + field.size();
    const auto result = std::from_chars(begin, end, out);
    return result.ec == std::errc{} && result.ptr == end;
}

std::string checksum_hex(std::uint64_t value) {
    std::ostringstream out;
    out << std::hex << std::setw(16) << std::setfill('0') << value;
    return out.str();
}

}  // namespace

std::uint64_t fnv1a64(const std::string& data, std::uint64_t seed) {
    std::uint64_t value = seed;
    for (const unsigned char byte : data) {
        value ^= byte;
        value *= kFnvPrime;
    }
    return value;
}

std::string replay_text(const std::string& text, std::string* error) {
    OrderBook book;
    std::string payload;
    std::string output;
    std::uint64_t events = 0;
    std::uint64_t trade_count = 0;

    std::istringstream input(text);
    std::string raw;
    while (std::getline(input, raw)) {
        std::string_view line = trim(raw);
        if (line.empty() || line.front() == '#') {
            continue;
        }
        ++events;

        std::string command;
        std::vector<Trade> trades;
        std::optional<ErrorCode> rejection;

        const auto fields = split(line);
        command = upper(trim(fields[0]));

        if (command == "A") {
            if (fields.size() != 5) {
                rejection = ErrorCode::BadArity;
            } else {
                std::int64_t id = 0;
                std::int64_t price = 0;
                std::int64_t qty = 0;
                const std::string side_text = upper(trim(fields[2]));
                if (!parse_i64(fields[1], id) || !parse_i64(fields[3], price) || !parse_i64(fields[4], qty)) {
                    rejection = ErrorCode::BadNumber;
                } else if (side_text != "B" && side_text != "S") {
                    rejection = ErrorCode::BadSide;
                } else {
                    const Side side = side_text == "B" ? Side::Buy : Side::Sell;
                    auto result = book.add(id, side, price, qty);
                    if (!result) {
                        rejection = result.error();
                    } else {
                        trades = std::move(*result);
                    }
                }
            }
        } else if (command == "C") {
            if (fields.size() != 2) {
                rejection = ErrorCode::BadArity;
            } else {
                std::int64_t id = 0;
                if (!parse_i64(fields[1], id)) {
                    rejection = ErrorCode::BadNumber;
                } else {
                    auto result = book.cancel(id);
                    if (!result) {
                        rejection = result.error();
                    }
                }
            }
        } else if (command == "M") {
            if (fields.size() != 4) {
                rejection = ErrorCode::BadArity;
            } else {
                std::int64_t id = 0;
                std::int64_t price = 0;
                std::int64_t qty = 0;
                if (!parse_i64(fields[1], id) || !parse_i64(fields[2], price) || !parse_i64(fields[3], qty)) {
                    rejection = ErrorCode::BadNumber;
                } else {
                    auto result = book.modify(id, price, qty);
                    if (!result) {
                        rejection = result.error();
                    } else {
                        trades = std::move(*result);
                    }
                }
            }
        } else {
            rejection = ErrorCode::BadCommand;
        }

        if (rejection) {
            const std::string line_out = "REJECT," + std::to_string(events) + "," + error_code(*rejection);
            output += line_out;
            output += '\n';
            payload += line_out;
            payload += '\n';
        } else {
            for (const Trade& trade : trades) {
                const std::string trade_line =
                    "TRADE," + std::to_string(trade.seq) + "," + std::to_string(trade.maker) + "," +
                    std::to_string(trade.taker) + "," + std::to_string(trade.price) + "," +
                    std::to_string(trade.qty);
                output += trade_line;
                output += '\n';
                payload += trade_line;
                payload += '\n';
                ++trade_count;
            }
        }

        const Snapshot snapshot = book.snapshot();
        const std::string book_line =
            "BOOK," + std::to_string(events) + "," + std::to_string(snapshot.best_bid) + "," +
            std::to_string(snapshot.bid_qty) + "," + std::to_string(snapshot.best_ask) + "," +
            std::to_string(snapshot.ask_qty) + "," + std::to_string(snapshot.open_orders) + "," +
            std::to_string(snapshot.open_qty) + "," + std::to_string(snapshot.traded_qty);
        output += book_line;
        output += '\n';
        payload += book_line;
        payload += '\n';

        try {
            book.check_invariants();
        } catch (const std::exception& exception) {
            if (error != nullptr) {
                *error = exception.what();
            }
            return output;
        }
    }

    const std::uint64_t checksum = fnv1a64(payload);
    output += "END," + std::to_string(events) + "," + std::to_string(trade_count) + "," +
              std::to_string(book.open_orders()) + "," + std::to_string(book.open_qty()) + "," +
              std::to_string(book.traded_qty()) + "," + std::to_string(book.cancelled_qty()) + "," +
              checksum_hex(checksum) + "\n";
    return output;
}

}  // namespace orderbook
