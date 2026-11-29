"""Commodity futures fair value, implied convenience and roll yield.

Cost-of-carry with continuous compounding:

    F = S · exp((r + storage − convenience) · T)

``storage`` and ``convenience`` are annualised proportional costs and benefits.
A market in contango has F > S; backwardation has F < S and usually signals a
high convenience yield. These are fair-value identities, not forecasts.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

from ._validate import require_positive


@dataclass(frozen=True)
class CommodityQuote:
    spot: float
    domestic_rate: float
    storage: float
    convenience: float
    tenor: float
    futures: float

    @property
    def basis(self) -> float:
        return self.futures - self.spot

    @property
    def annualized_carry(self) -> float:
        return (self.domestic_rate + self.storage - self.convenience)

    @property
    def structure(self) -> str:
        if self.futures > self.spot * (1.0 + 1e-12):
            return "contango"
        if self.futures < self.spot * (1.0 - 1e-12):
            return "backwardation"
        return "flat"


def fair_futures(
    spot: float,
    domestic_rate: float,
    storage: float,
    convenience: float,
    tenor: float,
) -> CommodityQuote:
    require_positive("spot", spot)
    require_positive("tenor", tenor)
    if storage < 0:
        raise ValueError("storage cannot be negative")
    if convenience < 0:
        raise ValueError("convenience yield cannot be negative")
    futures = spot * math.exp((domestic_rate + storage - convenience) * tenor)
    return CommodityQuote(spot, domestic_rate, storage, convenience, tenor, futures)


def implied_convenience(
    spot: float,
    futures: float,
    domestic_rate: float,
    storage: float,
    tenor: float,
) -> float:
    """Convenience yield implied by a market futures price."""
    require_positive("spot", spot)
    require_positive("futures", futures)
    require_positive("tenor", tenor)
    if storage < 0:
        raise ValueError("storage cannot be negative")
    return domestic_rate + storage - math.log(futures / spot) / tenor


@dataclass(frozen=True)
class RollYield:
    front: float
    back: float
    months: float
    roll: float
    annualized: float
    structure: str


def roll_yield(front: float, back: float, months: float) -> RollYield:
    """Roll return for a long position moving from ``front`` to ``back``.

    The long holder sells the expiring contract at ``front`` and buys the next
    at ``back``, so the roll is ``(front - back) / back``. Backwardation
    (front > back) produces a positive roll.
    """
    require_positive("front", front)
    require_positive("back", back)
    require_positive("months", months)
    roll = (front - back) / back
    annualized = (1.0 + roll) ** (12.0 / months) - 1.0 if roll > -1.0 else -1.0
    structure = "backwardation" if front > back else ("contango" if front < back else "flat")
    return RollYield(front, back, months, roll, annualized, structure)


def curve_table(quotes: Iterable[CommodityQuote]) -> list[dict[str, float | str]]:
    return [
        {
            "tenor": quote.tenor,
            "futures": quote.futures,
            "basis": quote.basis,
            "annualized_carry": quote.annualized_carry,
            "structure": quote.structure,
        }
        for quote in quotes
    ]


def hedge_ratio(spot_exposure: float, futures_price: float, contract_size: float) -> float:
    """Number of futures contracts that offset a spot exposure.

    Price risk per contract is ``futures_price * contract_size``. The result is
    negative for a long spot hedged with short futures.
    """
    require_positive("futures_price", futures_price)
    require_positive("contract_size", contract_size)
    return -spot_exposure / (futures_price * contract_size)
