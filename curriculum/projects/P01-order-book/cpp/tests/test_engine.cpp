#include "orderbook/engine.hpp"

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

void test_basic_cross() {
    orderbook::OrderBook book;
    auto sell = book.add(1, orderbook::Side::Sell, 100, 10);
    check(sell.has_value(), "basic: resting sell accepted");
    auto buy = book.add(2, orderbook::Side::Buy, 100, 10);
    check(buy.has_value() && buy->size() == 1, "basic: crossing buy produces one trade");
    check(book.open_orders() == 0, "basic: book is empty after full fill");
    check(book.traded_qty() == 10, "basic: traded quantity is 10");
    book.check_invariants();
}

void test_price_time() {
    orderbook::OrderBook book;
    auto first = book.add(1, orderbook::Side::Sell, 101, 5);
    auto second = book.add(2, orderbook::Side::Sell, 101, 7);
    check(first.has_value() && second.has_value(), "priority: resting sells accepted");
    auto buy = book.add(3, orderbook::Side::Buy, 101, 6);
    check(buy.has_value() && buy->size() == 2, "priority: two maker fills");
    if (buy && buy->size() == 2) {
        check((*buy)[0].maker == 1 && (*buy)[0].qty == 5, "priority: first order fills first");
        check((*buy)[1].maker == 2 && (*buy)[1].qty == 1, "priority: second order fills second");
    }
    book.check_invariants();
}

void test_modify_priority() {
    orderbook::OrderBook book;
    auto first = book.add(1, orderbook::Side::Buy, 99, 10);
    auto second = book.add(2, orderbook::Side::Buy, 99, 5);
    check(first.has_value() && second.has_value(), "modify: resting bids accepted");
    auto decrease = book.modify(1, 99, 6);
    check(decrease.has_value(), "modify: quantity decrease accepted");
    auto sell = book.add(3, orderbook::Side::Sell, 99, 6);
    check(sell.has_value() && sell->size() == 1, "modify: sell fills one maker");
    if (sell && sell->size() == 1) {
        check((*sell)[0].maker == 1, "modify: decreased order keeps priority");
    }
    book.check_invariants();
}

void test_rejections() {
    orderbook::OrderBook book;
    check(book.add(1, orderbook::Side::Buy, 100, 5).has_value(), "reject: first add accepted");
    check(!book.add(1, orderbook::Side::Sell, 101, 5).has_value(), "reject: duplicate id");
    check(!book.add(2, orderbook::Side::Buy, 0, 5).has_value(), "reject: non-positive price");
    check(!book.add(3, orderbook::Side::Buy, 100, 0).has_value(), "reject: non-positive quantity");
    check(!book.cancel(99).has_value(), "reject: unknown cancel");
    book.check_invariants();
}

void test_crossing_modify() {
    orderbook::OrderBook book;
    auto bid = book.add(1, orderbook::Side::Buy, 100, 5);
    auto ask = book.add(2, orderbook::Side::Sell, 101, 4);
    check(bid.has_value() && ask.has_value(), "modify: initial book accepted");
    auto result = book.modify(1, 101, 4);
    check(result.has_value() && result->size() == 1, "modify: repriced order trades");
    if (result && result->size() == 1) {
        check((*result)[0].price == 101 && (*result)[0].qty == 4, "modify: trade at maker price");
    }
    book.check_invariants();
}

void test_replay_cases(const fs::path& cases_dir, const fs::path& expected_dir) {
    if (!fs::exists(cases_dir)) {
        std::cerr << "FAIL cases directory not found: " << cases_dir << "\n";
        ++failures;
        return;
    }
    std::vector<fs::path> tapes;
    for (const auto& entry : fs::directory_iterator(cases_dir)) {
        if (entry.path().extension() == ".tape") {
            tapes.push_back(entry.path());
        }
    }
    std::sort(tapes.begin(), tapes.end());
    check(!tapes.empty(), "replay: at least one tape exists");

    for (const auto& tape : tapes) {
        const fs::path expected = expected_dir / (tape.stem().string() + ".out");
        if (!fs::exists(expected)) {
            std::cerr << "FAIL missing expected output for " << tape.filename().string() << "\n";
            ++failures;
            continue;
        }
        std::string error;
        const std::string actual = orderbook::replay_text(read_file(tape), &error);
        const std::string wanted = read_file(expected);
        if (!error.empty()) {
            std::cerr << "FAIL " << tape.filename().string() << ": " << error << "\n";
            ++failures;
            continue;
        }
        if (actual == wanted) {
            ++checks;
            std::cout << "PASS " << tape.filename().string() << "\n";
            continue;
        }

        ++failures;
        std::cerr << "FAIL " << tape.filename().string() << " differs from expected output\n";
        std::istringstream actual_stream(actual);
        std::istringstream wanted_stream(wanted);
        std::string actual_line;
        std::string wanted_line;
        int line_number = 0;
        while (std::getline(actual_stream, actual_line) && std::getline(wanted_stream, wanted_line)) {
            ++line_number;
            if (actual_line != wanted_line) {
                std::cerr << "  first difference at line " << line_number << "\n";
                std::cerr << "  expected: " << wanted_line << "\n";
                std::cerr << "  actual:   " << actual_line << "\n";
                break;
            }
        }
    }
}

}  // namespace

int main(int argc, char** argv) {
    test_basic_cross();
    test_price_time();
    test_modify_priority();
    test_rejections();
    test_crossing_modify();

    const fs::path cases = argc > 1 ? fs::path(argv[1]) : fs::path("cases");
    const fs::path expected = argc > 2 ? fs::path(argv[2]) : fs::path("expected");
    test_replay_cases(cases, expected);

    if (failures != 0) {
        std::cerr << failures << " failure(s) across " << checks << " checks\n";
        return 1;
    }
    std::cout << "OK: " << checks << " checks passed\n";
    return 0;
}
