"""Execution schedules with explicit quantity invariants.

All schedules return slices whose quantities sum to at most the target. Any
remainder is reported, never silently dropped. A schedule is a plan, not a
fill; the simulator decides what actually executes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Sequence


@dataclass(frozen=True)
class Slice:
    index: int
    time_fraction: float
    quantity: float


@dataclass(frozen=True)
class Schedule:
    name: str
    target: float
    slices: tuple[Slice, ...]

    def __post_init__(self) -> None:
        if self.target <= 0:
            raise ValueError("target must be positive")
        if not self.slices:
            raise ValueError("a schedule needs at least one slice")
        if any(slice_.quantity < 0 for slice_ in self.slices):
            raise ValueError("slice quantities cannot be negative")
        total = self.total
        if total > self.target + 1e-9:
            raise ValueError("slice quantities exceed the target")
        if any(b.time_fraction <= a.time_fraction for a, b in zip(self.slices, self.slices[1:])):
            raise ValueError("slice times must be strictly increasing")

    @property
    def total(self) -> float:
        return sum(slice_.quantity for slice_ in self.slices)

    @property
    def unfilled(self) -> float:
        return max(0.0, self.target - self.total)


def _normalise(weights: Sequence[float]) -> list[float]:
    values = [max(0.0, float(weight)) for weight in weights]
    total = sum(values)
    if total <= 0:
        raise ValueError("weights must sum to a positive value")
    return [value / total for value in values]


def _build(name: str, target: float, weights: Sequence[float]) -> Schedule:
    if target <= 0:
        raise ValueError("target must be positive")
    parts = _normalise(weights)
    count = len(parts)
    slices = []
    allocated = 0.0
    for index, weight in enumerate(parts):
        # Put the rounding remainder in the final slice so the sum is exact.
        quantity = target * weight if index < count - 1 else target - allocated
        quantity = max(0.0, quantity)
        allocated += quantity
        slices.append(Slice(index, (index + 1) / count, quantity))
    return Schedule(name, target, tuple(slices))


def twap_schedule(target: float, slices: int) -> Schedule:
    """Equal quantity in equal time. The simplest liquidity-neutral baseline."""
    if slices <= 0:
        raise ValueError("slices must be positive")
    return _build("TWAP", target, [1.0] * slices)


def vwap_schedule(target: float, volume_profile: Sequence[float]) -> Schedule:
    """Proportional to forecast market volume in each interval."""
    if not volume_profile:
        raise ValueError("volume_profile cannot be empty")
    return _build("VWAP", target, volume_profile)


def u_shape_volume(slices: int, *, open_weight: float = 2.0, close_weight: float = 3.0) -> list[float]:
    """A simple U-shaped intraday volume profile: busy at the open and close."""
    if slices <= 0:
        raise ValueError("slices must be positive")
    if slices == 1:
        return [1.0]
    weights = []
    for index in range(slices):
        x = index / (slices - 1)
        # Parabola with minimum near midday and the requested endpoint weights.
        weights.append(1.0 + (open_weight - 1.0) * (1.0 - x) ** 2 + (close_weight - 1.0) * x ** 2)
    return weights


def pov_schedule(
    target: float,
    market_volumes: Sequence[float],
    participation: float,
    *,
    max_participation: float | None = None,
) -> Schedule:
    """Percentage-of-volume schedule, capped by ``max_participation``.

    The schedule fills at most ``participation`` of each interval's volume.
    If the target cannot be reached, the remainder is reported in
    :attr:`Schedule.unfilled`.
    """
    if target <= 0:
        raise ValueError("target must be positive")
    if not market_volumes:
        raise ValueError("market_volumes cannot be empty")
    if not 0 < participation <= 1:
        raise ValueError("participation must be in (0, 1]")
    cap = participation if max_participation is None else max_participation
    if not 0 < cap <= 1:
        raise ValueError("max_participation must be in (0, 1]")
    rate = min(participation, cap)
    count = len(market_volumes)
    slices = []
    remaining = target
    for index, volume in enumerate(market_volumes):
        if volume < 0:
            raise ValueError("market volumes cannot be negative")
        quantity = min(remaining, volume * rate)
        remaining -= quantity
        slices.append(Slice(index, (index + 1) / count, quantity))
    return Schedule(f"POV {rate:.0%}", target, tuple(slices))


def almgren_chriss_schedule(
    target: float,
    slices: int,
    *,
    volatility: float,
    temporary_impact: float,
    risk_aversion: float,
) -> Schedule:
    """Discrete Almgren-Chriss liquidation path under linear temporary impact.

    The remaining position decays as

        X(t) = Q · sinh(κ(T − t)) / sinh(κT),   κ = sqrt(λσ² / η)

    where ``λ`` is risk aversion, ``σ`` daily volatility and ``η`` the
    temporary impact coefficient. Higher risk aversion front-loads the
    schedule; lower risk aversion spreads it evenly.

    The model ignores permanent impact and constraints, so it is a baseline,
    not a production scheduler.
    """
    if slices <= 0:
        raise ValueError("slices must be positive")
    if volatility <= 0 or temporary_impact <= 0 or risk_aversion <= 0:
        raise ValueError("volatility, temporary_impact and risk_aversion must be positive")
    horizon = float(slices)
    kappa = math.sqrt(risk_aversion * volatility * volatility / temporary_impact)
    if kappa < 1e-9:
        return _build("Almgren-Chriss", target, [1.0] * slices)
    denominator = math.sinh(kappa * horizon)
    remaining = [target * math.sinh(kappa * (horizon - index)) / denominator for index in range(slices + 1)]
    quantities = [remaining[index] - remaining[index + 1] for index in range(slices)]
    # Clip numerical noise and normalise the last slice.
    quantities = [max(0.0, value) for value in quantities]
    total = sum(quantities)
    if total <= 0:
        raise ValueError("degenerate Almgren-Chriss schedule")
    quantities = [value * target / total for value in quantities]
    return Schedule(
        "Almgren-Chriss",
        target,
        tuple(Slice(index, (index + 1) / slices, quantity) for index, quantity in enumerate(quantities)),
    )


def schedule_summary(schedule: Schedule) -> dict[str, float | str]:
    return {
        "name": schedule.name,
        "target": schedule.target,
        "scheduled": schedule.total,
        "unfilled": schedule.unfilled,
        "slices": len(schedule.slices),
        "max_slice": max((slice_.quantity for slice_ in schedule.slices), default=0.0),
        "first_slice_fraction": schedule.slices[0].quantity / schedule.target,
    }


def compare_schedules(schedules: Iterable[Schedule]) -> list[dict[str, float | str]]:
    return [schedule_summary(schedule) for schedule in schedules]
