"""FX spot, forward, carry and cross-currency basis.

Compounding is continuous and time is in years. The covered-interest-parity
forward is

    F = S · exp((r_domestic − (r_foreign + basis)) · T)

where ``basis`` is a spread added to the foreign rate. A positive basis makes
the foreign currency more expensive to fund through FX swaps and reduces the
hedged return of a long-foreign position. Market quote conventions differ by
pair; the formula, not the label, is the contract.

This module prices forwards from rates. It does not forecast spot.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

from ._validate import require_positive


@dataclass(frozen=True)
class ForwardQuote:
    spot: float
    domestic_rate: float
    foreign_rate: float
    tenor: float
    basis_bp: float
    forward: float

    @property
    def points(self) -> float:
        return self.forward - self.spot

    @property
    def annualized_basis(self) -> float:
        return self.basis_bp / 10_000.0


def fx_forward(
    spot: float,
    domestic_rate: float,
    foreign_rate: float,
    tenor: float,
    *,
    basis_bp: float = 0.0,
) -> ForwardQuote:
    require_positive("spot", spot)
    require_positive("tenor", tenor)
    basis = basis_bp / 10_000.0
    forward = spot * math.exp((domestic_rate - foreign_rate - basis) * tenor)
    return ForwardQuote(spot, domestic_rate, foreign_rate, tenor, basis_bp, forward)


def implied_basis_bp(
    spot: float,
    forward: float,
    domestic_rate: float,
    foreign_rate: float,
    tenor: float,
) -> float:
    """Basis implied by a market forward, in basis points."""
    require_positive("spot", spot)
    require_positive("forward", forward)
    require_positive("tenor", tenor)
    return (domestic_rate - foreign_rate - math.log(forward / spot) / tenor) * 10_000.0


@dataclass(frozen=True)
class HedgedCarry:
    forward: float
    foreign_investment: float
    domestic_funding: float
    hedged_return: float
    annualized_return: float


def hedged_carry(
    spot: float,
    domestic_rate: float,
    foreign_rate: float,
    tenor: float,
    *,
    basis_bp: float = 0.0,
) -> HedgedCarry:
    """Return on 1 unit of domestic capital, hedged with an FX forward.

    Buy foreign spot, invest at the foreign rate, sell the proceeds forward.
    The domestic funding cost is compounded at the domestic rate. Under CIP
    with zero basis the result is zero; a positive basis makes it negative.
    """
    quote = fx_forward(spot, domestic_rate, foreign_rate, tenor, basis_bp=basis_bp)
    foreign = quote.forward / spot * math.exp(foreign_rate * tenor)
    domestic = math.exp(domestic_rate * tenor)
    result = foreign - domestic
    annualized = (foreign / domestic) ** (1.0 / tenor) - 1.0 if foreign > 0 else -1.0
    return HedgedCarry(quote.forward, foreign, domestic, result, annualized)


@dataclass(frozen=True)
class CarryScenario:
    spot_move: float
    spot_end: float
    foreign_value: float
    funding: float
    pnl: float
    return_pct: float


def unhedged_carry_scenarios(
    spot: float,
    domestic_rate: float,
    foreign_rate: float,
    tenor: float,
    *,
    moves: Iterable[float] = (-0.30, -0.20, -0.10, -0.05, 0.0, 0.05, 0.10),
) -> list[CarryScenario]:
    """Long-foreign, unhedged carry P&L on 1 unit of domestic capital.

    ``moves`` are proportional spot changes (``0.10`` = +10%). A positive P&L
    means the foreign investment beat domestic funding.
    """
    require_positive("spot", spot)
    require_positive("tenor", tenor)
    funding = math.exp(domestic_rate * tenor)
    rows: list[CarryScenario] = []
    for move in moves:
        if move <= -1.0:
            raise ValueError("spot move must be greater than -100%")
        spot_end = spot * (1.0 + move)
        foreign = spot_end / spot * math.exp(foreign_rate * tenor)
        pnl = foreign - funding
        rows.append(
            CarryScenario(
                spot_move=move,
                spot_end=spot_end,
                foreign_value=foreign,
                funding=funding,
                pnl=pnl,
                return_pct=pnl / funding,
            )
        )
    return rows


@dataclass(frozen=True)
class TriangularEdge:
    implied_cross: float
    market_cross: float
    edge_bp: float
    profitable: bool
    action: str
    profit_per_unit: float


def triangular_edge(
    eurusd: float,
    usdjpy: float,
    eurjpy: float,
    *,
    cost_bp: float = 0.0,
) -> TriangularEdge:
    """Compare a quoted EUR/JPY cross with its USD-implied value.

    Prices are quoted as units of the second currency per unit of the first.
    ``edge_bp`` is positive when the market cross is rich versus the USD legs.
    """
    require_positive("eurusd", eurusd)
    require_positive("usdjpy", usdjpy)
    require_positive("eurjpy", eurjpy)
    if cost_bp < 0:
        raise ValueError("cost_bp must be non-negative")
    implied = eurusd * usdjpy
    edge = (eurjpy / implied - 1.0) * 10_000.0
    profitable = abs(edge) > cost_bp
    if edge > 0:
        action = "buy EUR via USD, sell EUR/JPY"
        profit = (eurjpy / implied - 1.0) - cost_bp / 10_000.0
    else:
        action = "buy EUR/JPY, sell EUR via USD"
        profit = (implied / eurjpy - 1.0) - cost_bp / 10_000.0
    return TriangularEdge(implied, eurjpy, edge, profitable, action, profit if profitable else 0.0)


@dataclass(frozen=True)
class CarryPair:
    name: str
    spot: float
    domestic_rate: float
    foreign_rate: float
    tenor: float
    basis_bp: float


def carry_table(pairs: Iterable[CarryPair]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for pair in pairs:
        carry = hedged_carry(
            pair.spot,
            pair.domestic_rate,
            pair.foreign_rate,
            pair.tenor,
            basis_bp=pair.basis_bp,
        )
        rows.append(
            {
                "name": pair.name,
                "spot": pair.spot,
                "domestic_rate": pair.domestic_rate,
                "foreign_rate": pair.foreign_rate,
                "rate_differential": pair.foreign_rate - pair.domestic_rate,
                "basis_bp": pair.basis_bp,
                "forward": carry.forward,
                "hedged_return": carry.hedged_return,
                "annualized_return": carry.annualized_return,
            }
        )
    return rows
