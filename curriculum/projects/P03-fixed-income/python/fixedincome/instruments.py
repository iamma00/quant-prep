"""Fixed-income instruments used by the curve bootstrapper.

Time is measured in years from the curve date. Frequencies are payments per
year. The model is deliberately calendar-free: it teaches curve construction
and risk, not day-count conventions. A production curve engine must replace
the year fractions with the traded conventions.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Deposit:
    tenor: float
    rate: float

    def __post_init__(self) -> None:
        if self.tenor <= 0:
            raise ValueError("deposit tenor must be positive")
        if self.rate <= -1:
            raise ValueError("deposit rate must be greater than -100%")

    @property
    def maturity(self) -> float:
        return self.tenor


@dataclass(frozen=True)
class Swap:
    tenor: float
    rate: float
    frequency: int = 1

    def __post_init__(self) -> None:
        if self.tenor <= 0:
            raise ValueError("swap tenor must be positive")
        if self.frequency <= 0:
            raise ValueError("swap frequency must be positive")
        if self.rate <= -1:
            raise ValueError("swap rate must be greater than -100%")

    @property
    def maturity(self) -> float:
        return self.tenor

    def payment_times(self) -> list[float]:
        step = 1.0 / self.frequency
        count = max(1, round(self.tenor * self.frequency))
        return [step * index for index in range(1, count + 1)]


@dataclass(frozen=True)
class Bond:
    maturity: float
    coupon: float
    frequency: int = 1

    def __post_init__(self) -> None:
        if self.maturity <= 0:
            raise ValueError("bond maturity must be positive")
        if self.frequency <= 0:
            raise ValueError("bond frequency must be positive")
        if self.coupon < 0:
            raise ValueError("bond coupon cannot be negative")

    def payment_times(self) -> list[float]:
        step = 1.0 / self.frequency
        count = max(1, round(self.maturity * self.frequency))
        return [step * index for index in range(1, count + 1)]
