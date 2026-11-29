"""A readable reference limit order book with price-time priority.

The engine is deliberately small. Correctness is protected by explicit
invariants, not by clever data structures. The C++23 implementation in this
project must produce the same trade and snapshot stream for the same tape.

Conventions
-----------
* Prices are integer ticks. No floating point enters the book.
* Sides are ``B`` (buy) and ``S`` (sell).
* An order id is unique for the life of the book. A cancelled id cannot be
  reused.
* Trades execute at the resting (maker) price.
* A quantity decrease at the same price keeps priority; a price change or a
  quantity increase loses priority. A repriced order is matched before it
  rests, exactly like a new aggressive order.
* Quantities are conserved across both sides. Every trade consumes quantity
  from a buyer and a seller, so with submitted quantity ``S``, traded volume
  ``T``, cancelled quantity ``C`` and open quantity ``O``:
  ``S = 2T + C + O``.
"""

from __future__ import annotations

from bisect import insort
from collections import deque
from dataclasses import dataclass, field
from typing import Sequence


class BookError(Exception):
    """A rejected event. The book state is unchanged."""

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


@dataclass
class Order:
    id: int
    side: str
    price: int
    qty: int
    seq: int


@dataclass(frozen=True)
class Trade:
    seq: int
    maker: int
    taker: int
    price: int
    qty: int


@dataclass(frozen=True)
class Snapshot:
    event: int
    best_bid: int
    bid_qty: int
    best_ask: int
    ask_qty: int
    open_orders: int
    open_qty: int
    traded_qty: int


@dataclass
class _Level:
    orders: deque[int] = field(default_factory=deque)
    qty: int = 0


class OrderBook:
    """Price-time priority limit order book."""

    def __init__(self) -> None:
        self._orders: dict[int, Order] = {}
        self._levels: dict[str, dict[int, _Level]] = {"B": {}, "S": {}}
        # Bid prices ascend, so the best bid is the last element. Ask prices
        # ascend, so the best ask is the first element.
        self._prices: dict[str, list[int]] = {"B": [], "S": []}
        self._next_seq = 1
        self._next_trade_seq = 1
        self._submitted_qty = 0
        self._cancelled_qty = 0
        self._traded_qty = 0
        self._open_qty = 0
        self.events = 0
        self.trades: list[Trade] = []

    # ------------------------------------------------------------------ views
    @property
    def open_orders(self) -> int:
        return len(self._orders)

    @property
    def open_qty(self) -> int:
        return self._open_qty

    @property
    def submitted_qty(self) -> int:
        return self._submitted_qty

    @property
    def cancelled_qty(self) -> int:
        return self._cancelled_qty

    @property
    def traded_qty(self) -> int:
        return self._traded_qty

    def order(self, order_id: int) -> Order | None:
        return self._orders.get(order_id)

    def best_bid(self) -> tuple[int, int] | None:
        if not self._prices["B"]:
            return None
        price = self._prices["B"][-1]
        return price, self._levels["B"][price].qty

    def best_ask(self) -> tuple[int, int] | None:
        if not self._prices["S"]:
            return None
        price = self._prices["S"][0]
        return price, self._levels["S"][price].qty

    def depth(self, side: str, levels: int = 5) -> list[tuple[int, int]]:
        """Return up to ``levels`` price levels, best first."""
        if side not in self._levels:
            raise ValueError("side must be B or S")
        prices = self._prices[side]
        ordered = list(reversed(prices)) if side == "B" else list(prices)
        return [(price, self._levels[side][price].qty) for price in ordered[:levels]]

    def snapshot(self) -> Snapshot:
        bid = self.best_bid()
        ask = self.best_ask()
        return Snapshot(
            event=self.events,
            best_bid=bid[0] if bid else 0,
            bid_qty=bid[1] if bid else 0,
            best_ask=ask[0] if ask else 0,
            ask_qty=ask[1] if ask else 0,
            open_orders=len(self._orders),
            open_qty=self._open_qty,
            traded_qty=self._traded_qty,
        )

    # --------------------------------------------------------------- mutations
    def add(self, order_id: int, side: str, price: int, qty: int) -> list[Trade]:
        """Submit a limit order and return the trades it generated."""
        self.events += 1
        self._validate_new_order(order_id, side, price, qty)
        order = Order(order_id, side, price, qty, self._next_seq)
        self._next_seq += 1
        self._submitted_qty += qty
        trades = self._execute(order)
        if order.qty:
            self._rest(order)
        return trades

    def cancel(self, order_id: int) -> int:
        """Cancel the remaining quantity. Returns the cancelled quantity."""
        self.events += 1
        order = self._orders.get(order_id)
        if order is None:
            raise BookError("UNKNOWN_ID", f"cancel {order_id}")
        qty = order.qty
        self._remove(order)
        self._cancelled_qty += qty
        return qty

    def modify(self, order_id: int, price: int, qty: int) -> list[Trade]:
        """Cancel/replace or in-place decrease. Returns generated trades.

        * Same price and a smaller quantity: priority retained.
        * Same price and a larger quantity: priority retained, extra quantity
          submitted (this is a deliberate simplification of some venues).
        * New price: the old remainder is cancelled and the order is submitted
          again at the back of the queue. It may trade immediately.
        """
        self.events += 1
        if price <= 0:
            raise BookError("BAD_PRICE", f"modify {order_id}")
        if qty <= 0:
            raise BookError("BAD_QTY", f"modify {order_id}")
        order = self._orders.get(order_id)
        if order is None:
            raise BookError("UNKNOWN_ID", f"modify {order_id}")

        if price == order.price:
            if qty <= order.qty:
                delta = order.qty - qty
                self._cancelled_qty += delta
                self._open_qty -= delta
                self._levels[order.side][price].qty -= delta
                order.qty = qty
                return []
            extra = qty - order.qty
            self._submitted_qty += extra
            self._open_qty += extra
            order.qty = qty
            self._levels[order.side][price].qty += extra
            return []

        # Price change: cancel the old remainder, submit the new order.
        old_qty = order.qty
        old_side = order.side
        self._remove(order)
        self._cancelled_qty += old_qty
        new_order = Order(order_id, old_side, price, qty, self._next_seq)
        self._next_seq += 1
        self._submitted_qty += qty
        trades = self._execute(new_order)
        if new_order.qty:
            self._rest(new_order)
        return trades

    # ---------------------------------------------------------------- matching
    def _execute(self, taker: Order) -> list[Trade]:
        trades: list[Trade] = []
        opposite = "S" if taker.side == "B" else "B"
        while taker.qty and self._prices[opposite]:
            best = self._prices[opposite][0] if opposite == "S" else self._prices[opposite][-1]
            if taker.side == "B" and best > taker.price:
                break
            if taker.side == "S" and best < taker.price:
                break
            level = self._levels[opposite][best]
            while taker.qty and level.orders:
                maker_id = level.orders[0]
                maker = self._orders[maker_id]
                fill = min(taker.qty, maker.qty)
                taker.qty -= fill
                maker.qty -= fill
                level.qty -= fill
                self._open_qty -= fill
                self._traded_qty += fill
                trade = Trade(self._next_trade_seq, maker.id, taker.id, maker.price, fill)
                self._next_trade_seq += 1
                self.trades.append(trade)
                trades.append(trade)
                if maker.qty == 0:
                    level.orders.popleft()
                    del self._orders[maker.id]
                else:
                    break
            if not level.orders:
                del self._levels[opposite][best]
                self._prices[opposite].remove(best)
        return trades

    # ----------------------------------------------------------------- helpers
    def _validate_new_order(self, order_id: int, side: str, price: int, qty: int) -> None:
        if order_id in self._orders:
            raise BookError("DUP_ID", str(order_id))
        if side not in ("B", "S"):
            raise BookError("BAD_SIDE", side)
        if price <= 0:
            raise BookError("BAD_PRICE", str(price))
        if qty <= 0:
            raise BookError("BAD_QTY", str(qty))

    def _rest(self, order: Order) -> None:
        levels = self._levels[order.side]
        level = levels.get(order.price)
        if level is None:
            level = levels[order.price] = _Level()
            insort(self._prices[order.side], order.price)
        level.orders.append(order.id)
        level.qty += order.qty
        self._open_qty += order.qty
        self._orders[order.id] = order

    def _remove(self, order: Order) -> None:
        level = self._levels[order.side].get(order.price)
        if level is None or order.id not in level.orders:
            raise BookError("CORRUPT", f"order {order.id} not in its level")
        level.orders.remove(order.id)
        level.qty -= order.qty
        self._open_qty -= order.qty
        del self._orders[order.id]
        if not level.orders:
            del self._levels[order.side][order.price]
            self._prices[order.side].remove(order.price)

    # -------------------------------------------------------------- invariants
    def check_invariants(self) -> None:
        """Raise AssertionError if any structural or quantity invariant fails."""
        if self._open_qty < 0 or self._traded_qty < 0 or self._cancelled_qty < 0:
            raise AssertionError("negative aggregate quantity")
        if self._submitted_qty != 2 * self._traded_qty + self._cancelled_qty + self._open_qty:
            raise AssertionError(
                "quantity conservation across both sides: "
                f"submitted={self._submitted_qty} traded={self._traded_qty} "
                f"cancelled={self._cancelled_qty} open={self._open_qty}"
            )
        total_open = 0
        for side in ("B", "S"):
            for price, level in self._levels[side].items():
                if price <= 0:
                    raise AssertionError(f"non-positive price {price}")
                level_total = 0
                for order_id in level.orders:
                    order = self._orders.get(order_id)
                    if order is None:
                        raise AssertionError(f"level references unknown order {order_id}")
                    if order.side != side or order.price != price:
                        raise AssertionError(f"order {order_id} is in the wrong level")
                    if order.qty <= 0:
                        raise AssertionError(f"order {order_id} has non-positive quantity")
                    level_total += order.qty
                if level_total != level.qty:
                    raise AssertionError(f"level {side} {price} qty {level.qty} != {level_total}")
                total_open += level_total
        if total_open != self._open_qty:
            raise AssertionError(f"open qty {self._open_qty} != level total {total_open}")
        if self._prices["B"] != sorted(self._levels["B"]):
            raise AssertionError("bid price index out of sync")
        if self._prices["S"] != sorted(self._levels["S"]):
            raise AssertionError("ask price index out of sync")
        bid = self.best_bid()
        ask = self.best_ask()
        if bid and ask and bid[0] >= ask[0]:
            raise AssertionError(f"crossed book: bid {bid[0]} >= ask {ask[0]}")
        for trade in self.trades:
            if trade.qty <= 0:
                raise AssertionError(f"trade {trade.seq} has non-positive quantity")
            if trade.price <= 0:
                raise AssertionError(f"trade {trade.seq} has non-positive price")
