"""Transaction costs, break-even cost and capacity sensitivity.

The cost model is intentionally simple and explicit:

    net_return_t = gross_return_t - turnover_t * cost_bps / 10_000

Capacity adds a linear impact term per million of assets under management.
That is not a market-impact model; it is a sensitivity tool whose parameters
must be estimated from execution data before it is used for allocation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import fmean, stdev

from .sharpe import sharpe_ratio


@dataclass(frozen=True)
class CostScenario:
    aum_millions: float
    effective_cost_bps: float
    annual_return: float
    annual_volatility: float
    net_sharpe: float


def net_returns(
    gross_returns: list[float] | tuple[float, ...],
    turnover: list[float] | tuple[float, ...],
    cost_bps: float,
) -> list[float]:
    if len(gross_returns) != len(turnover):
        raise ValueError("gross_returns and turnover must have the same length")
    if cost_bps < 0:
        raise ValueError("cost_bps must be non-negative")
    rate = cost_bps / 10_000.0
    return [gross - trade * rate for gross, trade in zip(gross_returns, turnover)]


def break_even_cost_bps(
    gross_returns: list[float] | tuple[float, ...],
    turnover: list[float] | tuple[float, ...],
) -> float:
    """Cost in basis points at which average gross return becomes zero."""
    if len(gross_returns) != len(turnover):
        raise ValueError("gross_returns and turnover must have the same length")
    average_turnover = fmean(turnover)
    if average_turnover <= 0:
        raise ValueError("turnover must be positive on average")
    return fmean(gross_returns) / average_turnover * 10_000.0


def annualized_return(returns: list[float] | tuple[float, ...], periods_per_year: int = 252) -> float:
    if not returns:
        raise ValueError("returns cannot be empty")
    return fmean(returns) * periods_per_year


def annualized_volatility(returns: list[float] | tuple[float, ...], periods_per_year: int = 252) -> float:
    if len(returns) < 2:
        raise ValueError("at least two returns are required")
    return stdev(returns) * math.sqrt(periods_per_year)


def capacity_scenarios(
    gross_returns: list[float] | tuple[float, ...],
    turnover: list[float] | tuple[float, ...],
    aum_millions: list[float] | tuple[float, ...],
    *,
    base_cost_bps: float = 1.0,
    impact_bps_per_million: float = 0.5,
    periods_per_year: int = 252,
) -> list[CostScenario]:
    if any(value < 0 for value in aum_millions):
        raise ValueError("AUM cannot be negative")
    scenarios: list[CostScenario] = []
    for aum in aum_millions:
        effective = base_cost_bps + impact_bps_per_million * aum
        net = net_returns(gross_returns, turnover, effective)
        scenarios.append(
            CostScenario(
                aum_millions=aum,
                effective_cost_bps=effective,
                annual_return=annualized_return(net, periods_per_year),
                annual_volatility=annualized_volatility(net, periods_per_year),
                net_sharpe=sharpe_ratio(net, periods_per_year=periods_per_year),
            )
        )
    return scenarios


def cost_sensitivity(
    gross_returns: list[float] | tuple[float, ...],
    turnover: list[float] | tuple[float, ...],
    cost_grid_bps: list[float] | tuple[float, ...],
    *,
    periods_per_year: int = 252,
) -> list[dict[str, float]]:
    rows = []
    for cost in cost_grid_bps:
        net = net_returns(gross_returns, turnover, cost)
        rows.append(
            {
                "cost_bps": cost,
                "annual_return": annualized_return(net, periods_per_year),
                "net_sharpe": sharpe_ratio(net, periods_per_year=periods_per_year),
            }
        )
    return rows
