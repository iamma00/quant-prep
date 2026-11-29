// P01 C++23 reference engine.
//
// The semantics are defined by the Python implementation and the shared tapes
// in cases/. This header is intentionally small enough to audit: integer
// prices, price-time priority, explicit quantity accounting and an invariant
// check after every replayed event.

#pragma once

#include <cstdint>
#include <expected>
#include <functional>
#include <list>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <unordered_map>
#include <vector>

namespace orderbook {

inline constexpr std::uint64_t kFnvOffset = 14695981039346656037ULL;
inline constexpr std::uint64_t kFnvPrime = 1099511628211ULL;

enum class Side { Buy, Sell };

enum class ErrorCode {
    DupId,
    UnknownId,
    BadSide,
    BadPrice,
    BadQty,
    BadCommand,
    BadArity,
    BadNumber,
    Corrupt,
};

const char* error_code(ErrorCode code);

struct Order {
    std::int64_t id{};
    Side side{};
    std::int64_t price{};
    std::int64_t qty{};
    std::uint64_t seq{};
};

struct Trade {
    std::uint64_t seq{};
    std::int64_t maker{};
    std::int64_t taker{};
    std::int64_t price{};
    std::int64_t qty{};
};

struct Snapshot {
    std::int64_t best_bid{};
    std::int64_t bid_qty{};
    std::int64_t best_ask{};
    std::int64_t ask_qty{};
    std::int64_t open_orders{};
    std::int64_t open_qty{};
    std::int64_t traded_qty{};
};

class OrderBook {
public:
    OrderBook() = default;
    OrderBook(const OrderBook&) = delete;
    OrderBook& operator=(const OrderBook&) = delete;
    OrderBook(OrderBook&&) = default;
    OrderBook& operator=(OrderBook&&) = default;

    std::expected<std::vector<Trade>, ErrorCode> add(std::int64_t id, Side side, std::int64_t price, std::int64_t qty);
    std::expected<std::vector<Trade>, ErrorCode> modify(std::int64_t id, std::int64_t price, std::int64_t qty);
    std::expected<std::int64_t, ErrorCode> cancel(std::int64_t id);

    [[nodiscard]] Snapshot snapshot() const;
    [[nodiscard]] std::size_t open_orders() const { return orders_.size(); }
    [[nodiscard]] std::int64_t open_qty() const { return open_qty_; }
    [[nodiscard]] std::int64_t submitted_qty() const { return submitted_qty_; }
    [[nodiscard]] std::int64_t cancelled_qty() const { return cancelled_qty_; }
    [[nodiscard]] std::int64_t traded_qty() const { return traded_qty_; }
    [[nodiscard]] std::size_t trade_count() const { return trade_count_; }

    // Throws std::runtime_error with a precise message if an invariant fails.
    void check_invariants() const;

private:
    struct Level {
        std::list<Order*> orders;
        std::int64_t qty{};
    };

    using BidMap = std::map<std::int64_t, Level, std::greater<>>;
    using AskMap = std::map<std::int64_t, Level, std::less<>>;

    std::unordered_map<std::int64_t, std::unique_ptr<Order>> orders_;
    BidMap bids_;
    AskMap asks_;
    std::uint64_t next_seq_{1};
    std::uint64_t next_trade_seq_{1};
    std::size_t trade_count_{};
    std::int64_t submitted_qty_{};
    std::int64_t cancelled_qty_{};
    std::int64_t traded_qty_{};
    std::int64_t open_qty_{};

    std::vector<Trade> execute(Order& taker);
    void rest(Order& order);
    void remove(Order& order);
    void remove_from_level(Side side, Order& order);
    [[nodiscard]] std::optional<std::pair<std::int64_t, std::int64_t>> best_bid() const;
    [[nodiscard]] std::optional<std::pair<std::int64_t, std::int64_t>> best_ask() const;
};

// Replay helpers shared by the CLI and tests.
std::string replay_text(const std::string& text, std::string* error = nullptr);
std::uint64_t fnv1a64(const std::string& data, std::uint64_t seed = kFnvOffset);

}  // namespace orderbook
