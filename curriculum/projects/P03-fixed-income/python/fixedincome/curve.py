"""Discount-curve construction, interpolation and repricing.

The curve is a set of discount factors on annual (or deposit) pillars. Between
pillars, log-discount factors are interpolated linearly, which means forward
rates are piecewise constant. That is a deliberate, testable choice: it cannot
produce negative forwards from a positive, decreasing discount curve.

Bootstrapping is sequential. A deposit determines its own discount factor; a
par swap determines the final discount factor from the known earlier ones.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Sequence

from .instruments import Bond, Deposit, Swap


@dataclass(frozen=True)
class Curve:
    times: tuple[float, ...]
    dfs: tuple[float, ...]

    def __post_init__(self) -> None:
        if len(self.times) != len(self.dfs):
            raise ValueError("times and dfs must have the same length")
        if len(self.times) < 2:
            raise ValueError("a curve needs at least two pillars")
        if self.times[0] != 0.0 or self.dfs[0] != 1.0:
            raise ValueError("the curve must start at (0, 1)")
        if any(b <= a for a, b in zip(self.times, self.times[1:])):
            raise ValueError("pillar times must be strictly increasing")
        if any(df <= 0 for df in self.dfs):
            raise ValueError("discount factors must be positive")

    def df(self, t: float) -> float:
        if t < 0:
            raise ValueError("time cannot be negative")
        if t == 0:
            return 1.0
        times = self.times
        if t <= times[-1]:
            # Find the right pillar with a linear scan; curves here are small.
            for index in range(1, len(times)):
                if t <= times[index]:
                    left, right = times[index - 1], times[index]
                    weight = (t - left) / (right - left)
                    log_df = math.log(self.dfs[index - 1]) + weight * (
                        math.log(self.dfs[index]) - math.log(self.dfs[index - 1])
                    )
                    return math.exp(log_df)
            return self.dfs[-1]
        # Flat last forward rate beyond the final pillar.
        left, right = times[-2], times[-1]
        slope = (math.log(self.dfs[-1]) - math.log(self.dfs[-2])) / (right - left)
        return math.exp(math.log(self.dfs[-1]) + slope * (t - right))

    def zero(self, t: float) -> float:
        if t <= 0:
            raise ValueError("zero rate needs a positive maturity")
        return -math.log(self.df(t)) / t

    def forward(self, start: float, end: float) -> float:
        if end <= start:
            raise ValueError("end must be after start")
        return (math.log(self.df(start)) - math.log(self.df(end))) / (end - start)

    def bumped_parallel(self, bp: float) -> "Curve":
        shift = bp / 10_000.0
        return Curve(self.times, tuple(df * math.exp(-shift * t) for t, df in zip(self.times, self.dfs)))

    def bumped_key(self, tenor: float, bp: float) -> "Curve":
        """Bump one pillar's zero rate with a triangular (trapezoidal) profile.

        The zero-rate bump is ``bp`` at ``tenor`` and falls linearly to zero at
        the neighbouring pillars. This is the standard key-rate shape: it
        isolates one segment of the curve without moving distant pillars.
        """
        if tenor not in self.times:
            raise ValueError(f"tenor {tenor} is not a curve pillar")
        index = self.times.index(tenor)
        shift = bp / 10_000.0
        left = self.times[index - 1]
        right = (
            self.times[index + 1]
            if index + 1 < len(self.times)
            else tenor + (tenor - left)
        )
        if tenor <= left or right <= tenor:
            raise ValueError("cannot build a key-rate bump for this pillar")

        def bump(t: float) -> float:
            if t <= left or t >= right:
                return 0.0
            if t <= tenor:
                return shift * (t - left) / (tenor - left)
            return shift * (right - t) / (right - tenor)

        return Curve(
            self.times,
            tuple(df * math.exp(-bump(t) * t) for t, df in zip(self.times, self.dfs)),
        )

    def check_invariants(self) -> None:
        if self.dfs[0] != 1.0:
            raise AssertionError("df(0) must be 1")
        if any(b >= a for a, b in zip(self.dfs, self.dfs[1:])):
            raise AssertionError("discount factors must be strictly decreasing")
        for t in self.times[1:]:
            if self.zero(t) <= -1.0:
                raise AssertionError(f"zero rate below -100% at {t}")

    def table(self, tenors: Sequence[float] | None = None) -> list[dict[str, float]]:
        rows = []
        for t in tenors or self.times[1:]:
            rows.append({"tenor": t, "df": self.df(t), "zero": self.zero(t), "forward": self.forward(max(0.0, t - 1.0), t) if t > 0 else 0.0})
        return rows


@dataclass(frozen=True)
class Reprice:
    instrument: str
    maturity: float
    quoted: float
    model: float
    error_bps: float


@dataclass(frozen=True)
class BootstrapResult:
    curve: Curve
    reprices: tuple[Reprice, ...]

    @property
    def max_error_bps(self) -> float:
        return max(row.error_bps for row in self.reprices)


def _annuity(curve: Curve, swap: Swap) -> float:
    accrual = 1.0 / swap.frequency
    return sum(accrual * curve.df(t) for t in swap.payment_times())


def par_swap_rate(curve: Curve, tenor: float, frequency: int = 1) -> float:
    swap = Swap(tenor, 0.0, frequency)
    annuity = _annuity(curve, swap)
    if annuity <= 0:
        raise ValueError("non-positive annuity")
    return (1.0 - curve.df(tenor)) / annuity


def swap_pv(curve: Curve, swap: Swap, *, payer: bool = True) -> float:
    """PV of a par-notional swap. Payer pays fixed and receives float."""
    annuity = _annuity(curve, swap)
    floating = 1.0 - curve.df(swap.tenor)
    fixed = swap.rate * annuity
    return (floating - fixed) if payer else (fixed - floating)


def bond_price(curve: Curve, bond: Bond) -> float:
    coupon = bond.coupon / bond.frequency
    price = sum(coupon * curve.df(t) for t in bond.payment_times())
    price += curve.df(bond.maturity)
    return price


def bond_price_at_horizon(curve: Curve, bond: Bond, horizon: float) -> float:
    """Price after ``horizon`` years under an unchanged curve.

    Remaining cash flows are discounted from their payment date back to the
    horizon using ``df(t) / df(horizon)``. Coupons paid at or before the
    horizon are excluded; the caller accounts for them as income.
    """
    if horizon < 0 or horizon >= bond.maturity:
        raise ValueError("horizon must be inside the bond's life")
    coupon = bond.coupon / bond.frequency
    price = 0.0
    for t in bond.payment_times():
        if t > horizon:
            price += coupon * curve.df(t) / curve.df(horizon)
    price += curve.df(bond.maturity) / curve.df(horizon)
    return price


def bootstrap(instruments: Iterable[Deposit | Swap]) -> BootstrapResult:
    items = sorted(instruments, key=lambda item: item.maturity)
    if not items:
        raise ValueError("at least one instrument is required")
    if len({item.maturity for item in items}) != len(items):
        raise ValueError("instrument maturities must be unique")

    times: list[float] = [0.0]
    dfs: list[float] = [1.0]

    def curve_with(candidate_time: float, candidate_df: float) -> Curve:
        return Curve(tuple(times + [candidate_time]), tuple(dfs + [candidate_df]))

    for item in items:
        maturity = item.maturity
        if maturity <= times[-1]:
            raise ValueError("instruments must be strictly increasing in maturity")
        if isinstance(item, Deposit):
            df = 1.0 / (1.0 + item.rate * item.tenor)
        elif isinstance(item, Swap):
            # Solve for the final discount factor so the swap reprices under
            # the curve exactly as it will be interpolated. Coupon dates
            # between the last known pillar and the new maturity depend on the
            # candidate factor, so a closed-form formula would be wrong here.
            payment_times = item.payment_times()
            if any(t > maturity + 1e-12 for t in payment_times):
                raise ValueError("swap payment schedule extends past maturity")
            unknown_coupons = [t for t in payment_times if t < maturity - 1e-12 and t > times[-1] + 1e-12]
            if unknown_coupons and len(times) < 2:
                raise ValueError(
                    "cannot bootstrap a swap whose coupon dates precede the first pillar; "
                    "add a deposit or a shorter instrument first"
                )

            def par(df_guess: float) -> float:
                curve = curve_with(maturity, df_guess)
                accrual = 1.0 / item.frequency
                annuity = sum(accrual * curve.df(t) for t in payment_times)
                if annuity <= 0:
                    raise ValueError("non-positive annuity during bootstrap")
                return (1.0 - curve.df(maturity)) / annuity

            low = 1e-12
            high = dfs[-1] * (1.0 - 1e-12)
            f_low = par(low) - item.rate
            f_high = par(high) - item.rate
            if f_low <= 0.0:
                raise ValueError(f"quoted swap rate is too high to bootstrap at {maturity}")
            if f_high >= 0.0:
                raise ValueError(
                    f"quoted swap rate is too low to bootstrap at {maturity}: curve is not monotone"
                )
            for _ in range(200):
                middle = 0.5 * (low + high)
                if par(middle) > item.rate:
                    low = middle
                else:
                    high = middle
                if high - low < 1e-15:
                    break
            df = 0.5 * (low + high)
        else:
            raise TypeError(f"unsupported instrument: {type(item).__name__}")
        if df <= 0 or df >= dfs[-1]:
            raise ValueError(f"bootstrap produced an invalid discount factor at {maturity}: {df}")
        times.append(float(maturity))
        dfs.append(df)

    curve = Curve(tuple(times), tuple(dfs))
    reprices: list[Reprice] = []
    for item in items:
        if isinstance(item, Deposit):
            model = (1.0 / curve.df(item.tenor) - 1.0) / item.tenor
        elif isinstance(item, Swap):
            model = par_swap_rate(curve, item.tenor, item.frequency)
        else:
            raise TypeError(f"unsupported instrument: {type(item).__name__}")
        error = (model - item.rate) * 10_000.0
        reprices.append(Reprice(type(item).__name__, item.maturity, item.rate, model, error))

    result = BootstrapResult(curve, tuple(reprices))
    curve.check_invariants()
    if result.max_error_bps > 1e-7:
        raise AssertionError(f"bootstrap does not reprice inputs: {result.max_error_bps} bps")
    return result


def sample_instruments() -> list[Deposit | Swap]:
    """A realistic-shaped USD-like curve for the demo."""
    return [
        Deposit(1 / 12, 0.0430),
        Deposit(3 / 12, 0.0435),
        Deposit(6 / 12, 0.0440),
        Swap(1.0, 0.0445),
        Swap(2.0, 0.0430),
        Swap(3.0, 0.0418),
        Swap(5.0, 0.0405),
        Swap(7.0, 0.0402),
        Swap(10.0, 0.0405),
        Swap(20.0, 0.0412),
        Swap(30.0, 0.0410),
    ]
