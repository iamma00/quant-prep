"""Synthetic execution simulator and implementation-shortfall decomposition.

The simulator is deliberately transparent:

    impact_bps = impact_coefficient · sqrt(participation) · volatility_bps
    fill_price = mid ± (half_spread + impact)

It is a sensitivity model, not a market-impact law. Every parameter must be
estimated from execution data before the output is used for allocation.

Implementation shortfall (IS) is signed so positive means cost:

    IS = side · Σ(fill_price − arrival_price) · fill_qty
         + side · (final_price − arrival_price) · unfilled_qty
         + fees

with ``side = +1`` for a buy and ``−1`` for a sell. The decomposition is exact:

    delay       = side · (first_fill_price − arrival) · target
    execution   = side · Σ(fill_price − first_fill_price) · fill_qty
    opportunity = side · (final_price − first_fill_price) · unfilled_qty
    fees        = fee_bps / 10_000 · Σ fill_price · fill_qty
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from .schedules import Schedule, Slice


@dataclass(frozen=True)
class Fill:
    index: int
    quantity: float
    mid: float
    price: float
    participation: float
    impact_bps: float


@dataclass(frozen=True)
class ExecutionResult:
    schedule: str
    side: int
    arrival_price: float
    first_fill_price: float
    final_price: float
    target: float
    filled: float
    unfilled: float
    average_price: float
    fills: tuple[Fill, ...]
    delay_cost: float
    execution_cost: float
    opportunity_cost: float
    fees: float
    total_cost: float
    total_bps: float
    max_participation: float
    mean_participation: float

    @property
    def components(self) -> dict[str, float]:
        return {
            "delay": self.delay_cost,
            "execution": self.execution_cost,
            "opportunity": self.opportunity_cost,
            "fees": self.fees,
            "total": self.total_cost,
        }


def _side_sign(side: str) -> int:
    value = side.upper()
    if value in ("B", "BUY", "LONG"):
        return 1
    if value in ("S", "SELL", "SHORT"):
        return -1
    raise ValueError("side must be buy or sell")


def simulate(
    schedule: Schedule,
    *,
    side: str,
    arrival_price: float,
    price_path: Sequence[float],
    interval_volume: Sequence[float],
    spread_bps: float = 2.0,
    volatility_bps: float = 150.0,
    impact_coefficient: float = 0.10,
    fee_bps: float = 0.5,
) -> ExecutionResult:
    """Execute ``schedule`` against a deterministic mid-price and volume path.

    ``price_path[i]`` is the mid at the *end* of interval ``i`` (the execution
    price for that slice). ``interval_volume[i]`` is the market volume in the
    same interval. Fractions are used directly; the caller chooses units.
    """
    if arrival_price <= 0:
        raise ValueError("arrival_price must be positive")
    if not price_path:
        raise ValueError("price_path cannot be empty")
    if len(price_path) != len(interval_volume):
        raise ValueError("price_path and interval_volume must have the same length")
    if len(schedule.slices) > len(price_path):
        raise ValueError("schedule has more slices than the market path")
    if spread_bps < 0 or volatility_bps < 0 or impact_coefficient < 0 or fee_bps < 0:
        raise ValueError("cost parameters cannot be negative")

    sign = _side_sign(side)
    fills: list[Fill] = []
    filled = 0.0
    notional = 0.0
    max_participation = 0.0
    participation_sum = 0.0

    for slice_ in schedule.slices:
        if slice_.quantity <= 0:
            continue
        mid = float(price_path[slice_.index])
        volume = float(interval_volume[slice_.index])
        if mid <= 0:
            raise ValueError("price path contains a non-positive price")
        if volume <= 0:
            continue
        participation = slice_.quantity / volume
        if participation > 1.0 + 1e-12:
            raise ValueError(
                f"slice {slice_.index} participation {participation:.3f} exceeds 100%; "
                "reduce the slice or add volume"
            )
        impact = impact_coefficient * math.sqrt(participation) * volatility_bps
        price = mid * (1.0 + sign * (spread_bps / 2.0 + impact) / 10_000.0)
        fills.append(Fill(slice_.index, slice_.quantity, mid, price, participation, impact))
        filled += slice_.quantity
        notional += price * slice_.quantity
        max_participation = max(max_participation, participation)
        participation_sum += participation

    if not fills:
        first_price = float(price_path[-1])
        average_price = 0.0
    else:
        first_price = fills[0].price
        average_price = notional / filled

    final_price = float(price_path[-1])
    unfilled = max(0.0, schedule.target - filled)
    average_price = average_price if filled else final_price

    delay = sign * (first_price - arrival_price) * schedule.target
    execution = sign * sum((fill.price - first_price) * fill.quantity for fill in fills)
    opportunity = sign * (final_price - first_price) * unfilled
    fees = fee_bps / 10_000.0 * notional
    total = delay + execution + opportunity + fees
    denominator = arrival_price * schedule.target
    total_bps = total / denominator * 10_000.0 if denominator else 0.0

    return ExecutionResult(
        schedule=schedule.name,
        side=sign,
        arrival_price=arrival_price,
        first_fill_price=first_price,
        final_price=final_price,
        target=schedule.target,
        filled=filled,
        unfilled=unfilled,
        average_price=average_price,
        fills=tuple(fills),
        delay_cost=delay,
        execution_cost=execution,
        opportunity_cost=opportunity,
        fees=fees,
        total_cost=total,
        total_bps=total_bps,
        max_participation=max_participation,
        mean_participation=(participation_sum / len(fills)) if fills else 0.0,
    )


def expected_cost_bps(
    participation: float,
    *,
    spread_bps: float = 2.0,
    volatility_bps: float = 150.0,
    impact_coefficient: float = 0.10,
    fee_bps: float = 0.5,
) -> float:
    """One-period cost estimate at a given participation rate."""
    if participation < 0 or participation > 1:
        raise ValueError("participation must be in [0, 1]")
    return spread_bps / 2.0 + impact_coefficient * math.sqrt(participation) * volatility_bps + fee_bps


def capacity_curve(
    participations: Sequence[float],
    *,
    spread_bps: float = 2.0,
    volatility_bps: float = 150.0,
    impact_coefficient: float = 0.10,
    fee_bps: float = 0.5,
) -> list[dict[str, float]]:
    return [
        {
            "participation": value,
            "cost_bps": expected_cost_bps(
                value,
                spread_bps=spread_bps,
                volatility_bps=volatility_bps,
                impact_coefficient=impact_coefficient,
                fee_bps=fee_bps,
            ),
        }
        for value in participations
    ]
