"""Fixed-income curve construction and interest-rate risk.

The package deliberately separates:

* :mod:`fixedincome.instruments` — cash-flow schedules;
* :mod:`fixedincome.curve` — bootstrapping, interpolation and repricing;
* :mod:`fixedincome.risk` — DV01, key rates, hedges and carry.

Times are year fractions and rates are decimals (0.04 = 4%).
"""

from .curve import (
    BootstrapResult,
    Curve,
    Reprice,
    bond_price,
    bond_price_at_horizon,
    bootstrap,
    par_swap_rate,
    sample_instruments,
    swap_pv,
)
from .instruments import Bond, Deposit, Swap
from .risk import (
    CarryRoll,
    KeyRateRow,
    SwapCarry,
    butterfly_curve,
    carry_and_roll_down,
    duration,
    hedge_ratio,
    instrument_pv,
    key_rate_dv01,
    key_rate_profile,
    parallel_dv01,
    scenario_pnl,
    swap_carry,
)

__all__ = [
    "Bond",
    "BootstrapResult",
    "CarryRoll",
    "Curve",
    "Deposit",
    "KeyRateRow",
    "Reprice",
    "Swap",
    "SwapCarry",
    "bond_price",
    "bond_price_at_horizon",
    "bootstrap",
    "butterfly_curve",
    "carry_and_roll_down",
    "duration",
    "hedge_ratio",
    "instrument_pv",
    "key_rate_dv01",
    "key_rate_profile",
    "par_swap_rate",
    "parallel_dv01",
    "sample_instruments",
    "scenario_pnl",
    "swap_carry",
    "swap_pv",
]
