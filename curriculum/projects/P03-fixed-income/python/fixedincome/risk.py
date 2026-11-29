"""Interest-rate risk: DV01, key-rate profiles, hedges and scenarios.

Sign convention
---------------
``dv01`` is the signed change in present value for a **+1 basis point**
parallel shift of zero rates, computed with a central difference. A plain
fixed-coupon bond therefore has a negative DV01; a payer swap (pay fixed,
receive floating) has a positive DV01.

Units
-----
Swaps are per unit notional, bonds per 100 of face value and deposits per 1 of
terminal value. A hedge ratio is unitless and is applied to the hedge
instrument's notional.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from .curve import Curve, bond_price, bond_price_at_horizon, swap_pv
from .instruments import Bond, Deposit, Swap

Instrument = Deposit | Swap | Bond


def instrument_pv(curve: Curve, instrument: Instrument, *, payer: bool = True) -> float:
    if isinstance(instrument, Deposit):
        return curve.df(instrument.tenor)
    if isinstance(instrument, Swap):
        return swap_pv(curve, instrument, payer=payer)
    if isinstance(instrument, Bond):
        return bond_price(curve, instrument)
    raise TypeError(f"unsupported instrument: {type(instrument).__name__}")


def _central_difference(
    curve: Curve,
    instrument: Instrument,
    bump: object,
    *,
    payer: bool,
    basis_points: float,
) -> float:
    half = basis_points / 2.0
    up = bump(curve, half)
    down = bump(curve, -half)
    return (instrument_pv(up, instrument, payer=payer) - instrument_pv(down, instrument, payer=payer)) / basis_points


def parallel_dv01(
    curve: Curve,
    instrument: Instrument,
    *,
    payer: bool = True,
    basis_points: float = 1.0,
) -> float:
    """Signed PV change for a +1bp parallel zero-rate shift."""
    if basis_points <= 0:
        raise ValueError("basis_points must be positive")
    return _central_difference(
        curve,
        instrument,
        lambda c, bp: c.bumped_parallel(bp),
        payer=payer,
        basis_points=basis_points,
    )


def key_rate_dv01(
    curve: Curve,
    instrument: Instrument,
    tenor: float,
    *,
    payer: bool = True,
    basis_points: float = 1.0,
) -> float:
    """Signed PV change for a +1bp bump of one curve pillar."""
    if basis_points <= 0:
        raise ValueError("basis_points must be positive")
    return _central_difference(
        curve,
        instrument,
        lambda c, bp: c.bumped_key(tenor, bp),
        payer=payer,
        basis_points=basis_points,
    )


@dataclass(frozen=True)
class KeyRateRow:
    tenor: float
    dv01: float
    share: float


def key_rate_profile(
    curve: Curve,
    instrument: Instrument,
    tenors: Sequence[float] | None = None,
    *,
    payer: bool = True,
) -> list[KeyRateRow]:
    """DV01 by pillar, plus each pillar's share of total absolute DV01."""
    selected = list(tenors or curve.times[1:])
    rows: list[KeyRateRow] = []
    for tenor in selected:
        if tenor not in curve.times:
            raise ValueError(f"tenor {tenor} is not a curve pillar")
        rows.append(KeyRateRow(tenor, key_rate_dv01(curve, instrument, tenor, payer=payer), 0.0))
    gross = sum(abs(row.dv01) for row in rows)
    return [
        KeyRateRow(row.tenor, row.dv01, (abs(row.dv01) / gross if gross else 0.0))
        for row in rows
    ]


def hedge_ratio(
    curve: Curve,
    instrument: Instrument,
    hedge: Instrument,
    *,
    payer: bool = True,
    hedge_payer: bool = True,
) -> float:
    """Notional of ``hedge`` that neutralises ``instrument``'s parallel DV01."""
    target = parallel_dv01(curve, instrument, payer=payer)
    offset = parallel_dv01(curve, hedge, payer=hedge_payer)
    if offset == 0:
        raise ValueError("hedge instrument has zero DV01")
    return -target / offset


def butterfly_curve(
    curve: Curve,
    short_tenor: float,
    belly_tenor: float,
    long_tenor: float,
    *,
    belly_bp: float = 25.0,
) -> Curve:
    """Wings +``belly_bp``, belly -2·``belly_bp`` (a classic curvature shock)."""
    for tenor in (short_tenor, belly_tenor, long_tenor):
        if tenor not in curve.times:
            raise ValueError(f"tenor {tenor} is not a curve pillar")
    if not short_tenor < belly_tenor < long_tenor:
        raise ValueError("tenors must be ordered short < belly < long")
    shifted = curve.bumped_key(short_tenor, belly_bp)
    shifted = shifted.bumped_key(belly_tenor, -2.0 * belly_bp)
    shifted = shifted.bumped_key(long_tenor, belly_bp)
    return shifted


def scenario_pnl(
    curve: Curve,
    instrument: Instrument,
    *,
    payer: bool = True,
    shifts_bp: Iterable[float] = (-50.0, -25.0, -10.0, -1.0, 0.0, 1.0, 10.0, 25.0, 50.0),
) -> list[dict[str, float]]:
    """PV and P&L versus base for a grid of parallel shifts."""
    base = instrument_pv(curve, instrument, payer=payer)
    rows = []
    for shift in shifts_bp:
        bumped = curve.bumped_parallel(shift)
        pv = instrument_pv(bumped, instrument, payer=payer)
        rows.append({"shift_bp": shift, "pv": pv, "pnl": pv - base})
    return rows


@dataclass(frozen=True)
class CarryRoll:
    current_price: float
    horizon_price: float
    coupon_income: float
    roll_down: float
    total_pnl: float
    total_return: float


def carry_and_roll_down(curve: Curve, bond: Bond, horizon: float) -> CarryRoll:
    """Coupon income plus price change from an unchanged curve.

    This excludes funding and reinvestment. It is the "carry and roll" part of
    return, not a full total-return attribution.
    """
    if horizon <= 0:
        raise ValueError("horizon must be positive")
    current = bond_price(curve, bond)
    horizon_price = bond_price_at_horizon(curve, bond, horizon)
    coupon = bond.coupon / bond.frequency
    coupons_paid = sum(coupon for t in bond.payment_times() if t <= horizon + 1e-12)
    roll = horizon_price - current
    total = roll + coupons_paid
    return CarryRoll(
        current_price=current,
        horizon_price=horizon_price,
        coupon_income=coupons_paid,
        roll_down=roll,
        total_pnl=total,
        total_return=total / current if current else 0.0,
    )


@dataclass(frozen=True)
class SwapCarry:
    fixed_leg: float
    floating_leg: float
    carry: float


def swap_carry(curve: Curve, swap: Swap, horizon: float, *, payer: bool = True) -> SwapCarry:
    """Fixed-minus-floating accrual over ``horizon`` under a static curve.

    The floating leg is approximated by the curve-implied forward over the
    horizon, so this is a first-order carry estimate rather than a full
    projection of the floating coupon schedule.
    """
    if horizon <= 0:
        raise ValueError("horizon must be positive")
    accrual = 1.0 / swap.frequency
    fixed = swap.rate * accrual * horizon * swap.frequency
    # Forward rate over the horizon period, simple-compounded.
    start = max(0.0, horizon - 1.0 / swap.frequency)
    forward = curve.forward(start, horizon) if horizon > start else 0.0
    floating = forward * accrual * horizon * swap.frequency
    carry = (fixed - floating) if payer else (floating - fixed)
    return SwapCarry(fixed_leg=fixed, floating_leg=floating, carry=carry)


def duration(curve: Curve, bond: Bond) -> float:
    """Macaulay-style modified duration approximated by the DV01."""
    price = bond_price(curve, bond)
    if price <= 0:
        raise ValueError("bond price must be positive")
    return -parallel_dv01(curve, bond) / price * 10_000.0
