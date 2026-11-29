#include "orderbook/engine.hpp"

#include <algorithm>
#include <optional>
#include <stdexcept>
#include <string>
#include <utility>

namespace orderbook {

const char* error_code(ErrorCode code) {
    switch (code) {
        case ErrorCode::DupId: return "DUP_ID";
        case ErrorCode::UnknownId: return "UNKNOWN_ID";
        case ErrorCode::BadSide: return "BAD_SIDE";
        case ErrorCode::BadPrice: return "BAD_PRICE";
        case ErrorCode::BadQty: return "BAD_QTY";
        case ErrorCode::BadCommand: return "BAD_COMMAND";
        case ErrorCode::BadArity: return "BAD_ARITY";
        case ErrorCode::BadNumber: return "BAD_NUMBER";
        case ErrorCode::Corrupt: return "CORRUPT";
    }
    return "UNKNOWN";
}

std::expected<std::vector<Trade>, ErrorCode> OrderBook::add(
    std::int64_t id, Side side, std::int64_t price, std::int64_t qty) {
    if (orders_.contains(id)) {
        return std::unexpected(ErrorCode::DupId);
    }
    if (price <= 0) {
        return std::unexpected(ErrorCode::BadPrice);
    }
    if (qty <= 0) {
        return std::unexpected(ErrorCode::BadQty);
    }

    Order order{id, side, price, qty, next_seq_++};
    submitted_qty_ += qty;
    auto trades = execute(order);
    if (order.qty > 0) {
        rest(order);
    }
    return trades;
}

std::expected<std::int64_t, ErrorCode> OrderBook::cancel(std::int64_t id) {
    auto it = orders_.find(id);
    if (it == orders_.end()) {
        return std::unexpected(ErrorCode::UnknownId);
    }
    const std::int64_t qty = it->second->qty;
    remove(*it->second);
    cancelled_qty_ += qty;
    return qty;
}

std::expected<std::vector<Trade>, ErrorCode> OrderBook::modify(
    std::int64_t id, std::int64_t price, std::int64_t qty) {
    if (price <= 0) {
        return std::unexpected(ErrorCode::BadPrice);
    }
    if (qty <= 0) {
        return std::unexpected(ErrorCode::BadQty);
    }
    auto it = orders_.find(id);
    if (it == orders_.end()) {
        return std::unexpected(ErrorCode::UnknownId);
    }

    Order* order = it->second.get();
    if (price == order->price) {
        if (qty <= order->qty) {
            const std::int64_t delta = order->qty - qty;
            cancelled_qty_ += delta;
            open_qty_ -= delta;
            if (order->side == Side::Buy) {
                bids_.at(price).qty -= delta;
            } else {
                asks_.at(price).qty -= delta;
            }
            order->qty = qty;
            return std::vector<Trade>{};
        }
        const std::int64_t extra = qty - order->qty;
        submitted_qty_ += extra;
        open_qty_ += extra;
        if (order->side == Side::Buy) {
            bids_.at(price).qty += extra;
        } else {
            asks_.at(price).qty += extra;
        }
        order->qty = qty;
        return std::vector<Trade>{};
    }

    const std::int64_t old_qty = order->qty;
    const Side old_side = order->side;
    remove(*order);
    cancelled_qty_ += old_qty;

    Order replacement{id, old_side, price, qty, next_seq_++};
    submitted_qty_ += qty;
    auto trades = execute(replacement);
    if (replacement.qty > 0) {
        rest(replacement);
    }
    return trades;
}

std::vector<Trade> OrderBook::execute(Order& taker) {
    std::vector<Trade> trades;
    if (taker.side == Side::Buy) {
        while (taker.qty > 0 && !asks_.empty()) {
            auto level_it = asks_.begin();
            const std::int64_t best = level_it->first;
            if (best > taker.price) {
                break;
            }
            Level& level = level_it->second;
            while (taker.qty > 0 && !level.orders.empty()) {
                Order* maker = level.orders.front();
                const std::int64_t fill = std::min(taker.qty, maker->qty);
                taker.qty -= fill;
                maker->qty -= fill;
                level.qty -= fill;
                open_qty_ -= fill;
                traded_qty_ += fill;
                trades.push_back(Trade{next_trade_seq_++, maker->id, taker.id, maker->price, fill});
                ++trade_count_;
                if (maker->qty == 0) {
                    level.orders.pop_front();
                    orders_.erase(maker->id);
                } else {
                    break;
                }
            }
            if (level.orders.empty()) {
                asks_.erase(level_it);
            }
        }
    } else {
        while (taker.qty > 0 && !bids_.empty()) {
            auto level_it = bids_.begin();
            const std::int64_t best = level_it->first;
            if (best < taker.price) {
                break;
            }
            Level& level = level_it->second;
            while (taker.qty > 0 && !level.orders.empty()) {
                Order* maker = level.orders.front();
                const std::int64_t fill = std::min(taker.qty, maker->qty);
                taker.qty -= fill;
                maker->qty -= fill;
                level.qty -= fill;
                open_qty_ -= fill;
                traded_qty_ += fill;
                trades.push_back(Trade{next_trade_seq_++, maker->id, taker.id, maker->price, fill});
                ++trade_count_;
                if (maker->qty == 0) {
                    level.orders.pop_front();
                    orders_.erase(maker->id);
                } else {
                    break;
                }
            }
            if (level.orders.empty()) {
                bids_.erase(level_it);
            }
        }
    }
    return trades;
}

void OrderBook::rest(Order& order) {
    auto stored = std::make_unique<Order>(order);
    Order* pointer = stored.get();
    orders_.emplace(order.id, std::move(stored));

    if (order.side == Side::Buy) {
        Level& level = bids_[order.price];
        level.orders.push_back(pointer);
        level.qty += order.qty;
    } else {
        Level& level = asks_[order.price];
        level.orders.push_back(pointer);
        level.qty += order.qty;
    }
    open_qty_ += order.qty;
}

void OrderBook::remove(Order& order) {
    auto it = orders_.find(order.id);
    if (it == orders_.end()) {
        throw std::runtime_error("corrupt book: order missing from id map");
    }
    Order* pointer = it->second.get();
    remove_from_level(pointer->side, *pointer);
    open_qty_ -= pointer->qty;
    orders_.erase(it);
}

void OrderBook::remove_from_level(Side side, Order& order) {
    if (side == Side::Buy) {
        auto it = bids_.find(order.price);
        if (it == bids_.end()) {
            throw std::runtime_error("corrupt book: bid level missing");
        }
        Level& level = it->second;
        auto position = std::find(level.orders.begin(), level.orders.end(), &order);
        if (position == level.orders.end()) {
            throw std::runtime_error("corrupt book: order missing from bid level");
        }
        level.qty -= order.qty;
        level.orders.erase(position);
        if (level.orders.empty()) {
            bids_.erase(it);
        }
        return;
    }

    auto it = asks_.find(order.price);
    if (it == asks_.end()) {
        throw std::runtime_error("corrupt book: ask level missing");
    }
    Level& level = it->second;
    auto position = std::find(level.orders.begin(), level.orders.end(), &order);
    if (position == level.orders.end()) {
        throw std::runtime_error("corrupt book: order missing from ask level");
    }
    level.qty -= order.qty;
    level.orders.erase(position);
    if (level.orders.empty()) {
        asks_.erase(it);
    }
}

std::optional<std::pair<std::int64_t, std::int64_t>> OrderBook::best_bid() const {
    if (bids_.empty()) {
        return std::nullopt;
    }
    return std::pair{bids_.begin()->first, bids_.begin()->second.qty};
}

std::optional<std::pair<std::int64_t, std::int64_t>> OrderBook::best_ask() const {
    if (asks_.empty()) {
        return std::nullopt;
    }
    return std::pair{asks_.begin()->first, asks_.begin()->second.qty};
}

Snapshot OrderBook::snapshot() const {
    auto bid = best_bid();
    auto ask = best_ask();
    return Snapshot{
        bid ? bid->first : 0,
        bid ? bid->second : 0,
        ask ? ask->first : 0,
        ask ? ask->second : 0,
        static_cast<std::int64_t>(orders_.size()),
        open_qty_,
        traded_qty_,
    };
}

void OrderBook::check_invariants() const {
    if (submitted_qty_ < 0 || cancelled_qty_ < 0 || traded_qty_ < 0 || open_qty_ < 0) {
        throw std::runtime_error("negative aggregate quantity");
    }
    if (submitted_qty_ != 2 * traded_qty_ + cancelled_qty_ + open_qty_) {
        throw std::runtime_error(
            "quantity conservation across both sides: submitted=" + std::to_string(submitted_qty_) +
            " traded=" + std::to_string(traded_qty_) + " cancelled=" + std::to_string(cancelled_qty_) +
            " open=" + std::to_string(open_qty_));
    }
    if (trade_count_ + 1 != next_trade_seq_) {
        throw std::runtime_error("trade sequence is out of sync");
    }

    std::int64_t total_open = 0;
    std::size_t total_orders = 0;
    const auto check_level = [&](const auto& levels, Side side) {
        for (const auto& [price, level] : levels) {
            if (price <= 0) {
                throw std::runtime_error("non-positive price in book");
            }
            std::int64_t level_total = 0;
            for (const Order* order : level.orders) {
                if (order == nullptr) {
                    throw std::runtime_error("null order in level");
                }
                if (order->side != side || order->price != price) {
                    throw std::runtime_error("order in the wrong level");
                }
                if (order->qty <= 0) {
                    throw std::runtime_error("non-positive order quantity");
                }
                auto it = orders_.find(order->id);
                if (it == orders_.end() || it->second.get() != order) {
                    throw std::runtime_error("level points at an order missing from the id map");
                }
                level_total += order->qty;
                ++total_orders;
            }
            if (level_total != level.qty) {
                throw std::runtime_error("level quantity does not equal the sum of its orders");
            }
            total_open += level_total;
        }
    };
    check_level(bids_, Side::Buy);
    check_level(asks_, Side::Sell);

    if (total_open != open_qty_) {
        throw std::runtime_error("open quantity does not equal the level total");
    }
    if (total_orders != orders_.size()) {
        throw std::runtime_error("id map and level lists disagree");
    }
    auto bid = best_bid();
    auto ask = best_ask();
    if (bid && ask && bid->first >= ask->first) {
        throw std::runtime_error("crossed book: bid >= ask");
    }
}

}  // namespace orderbook
