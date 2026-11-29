"""Sharpe ratios, probabilistic Sharpe and deflated Sharpe.

Definitions matter:

* :func:`sharpe_ratio` returns an annualised ratio from periodic returns.
* :func:`probabilistic_sharpe_ratio` and :func:`deflated_sharpe_ratio` expect a
  periodic (non-annualised) Sharpe ratio and the number of observations.
* The deflated ratio subtracts the expected maximum Sharpe from a search of
  ``trials`` strategies. It is the number that belongs in a research memo.

The implementation uses the skew- and kurtosis-adjusted standard error from
Bailey and Lopez de Prado. It is deliberately conservative: it does not assume
normal returns.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist, fmean, stdev

_NORMAL = NormalDist()
EULER_GAMMA = 0.5772156649015329


@dataclass(frozen=True)
class DeflatedSharpe:
    observed_sr: float
    benchmark_sr: float
    psr: float
    trials: int
    n_obs: int

    @property
    def passes(self) -> bool:
        """A conventional 95% threshold; the gate records the actual number."""
        return self.psr >= 0.95


def sharpe_ratio(
    returns: list[float] | tuple[float, ...],
    *,
    periods_per_year: int = 252,
    risk_free: float = 0.0,
) -> float:
    """Annualised Sharpe ratio from periodic returns."""
    if len(returns) < 2:
        raise ValueError("at least two returns are required")
    excess = [value - risk_free for value in returns]
    mean = fmean(excess)
    deviation = stdev(excess)
    if deviation == 0:
        return 0.0
    return mean / deviation * math.sqrt(periods_per_year)


def periodic_sharpe(returns: list[float] | tuple[float, ...]) -> float:
    if len(returns) < 2:
        raise ValueError("at least two returns are required")
    mean = fmean(returns)
    deviation = stdev(returns)
    return 0.0 if deviation == 0 else mean / deviation


def probabilistic_sharpe_ratio(
    sr: float,
    n_obs: int,
    *,
    skew: float = 0.0,
    kurtosis: float = 3.0,
    benchmark_sr: float = 0.0,
) -> float:
    """Probability that the true Sharpe exceeds ``benchmark_sr``.

    ``sr`` and ``benchmark_sr`` are periodic. ``kurtosis`` is the raw fourth
    moment (3 for a normal distribution), not excess kurtosis.
    """
    if n_obs < 2:
        raise ValueError("n_obs must be at least 2")
    variance = 1.0 - skew * sr + (kurtosis - 1.0) / 4.0 * sr * sr
    if variance <= 0:
        raise ValueError("invalid moments: Sharpe standard error is not positive")
    z = (sr - benchmark_sr) * math.sqrt(n_obs - 1) / math.sqrt(variance)
    return _NORMAL.cdf(z)


def expected_max_sharpe(trials: int, sr_std: float) -> float:
    """Expected maximum of ``trials`` independent zero-mean Sharpe estimates."""
    if trials < 1:
        raise ValueError("trials must be at least 1")
    if sr_std < 0:
        raise ValueError("sr_std must be non-negative")
    if trials == 1 or sr_std == 0:
        return 0.0
    first = _NORMAL.inv_cdf(1.0 - 1.0 / trials)
    second = _NORMAL.inv_cdf(1.0 - 1.0 / (trials * math.e))
    return sr_std * ((1.0 - EULER_GAMMA) * first + EULER_GAMMA * second)


def deflated_sharpe_ratio(
    sr: float,
    n_obs: int,
    trials: int,
    *,
    trial_sharpes: list[float] | tuple[float, ...] | None = None,
    sr_std: float | None = None,
    skew: float = 0.0,
    kurtosis: float = 3.0,
) -> DeflatedSharpe:
    """Deflate an observed Sharpe for the number of trials searched."""
    if trials < 1:
        raise ValueError("trials must be at least 1")
    if trial_sharpes is not None:
        if len(trial_sharpes) < 2:
            raise ValueError("trial_sharpes needs at least two observations")
        sr_std = stdev(trial_sharpes)
    if trials == 1:
        sr_std = 0.0
    if sr_std is None:
        raise ValueError("provide trial_sharpes or sr_std when trials > 1")
    benchmark = expected_max_sharpe(trials, sr_std)
    psr = probabilistic_sharpe_ratio(sr, n_obs, skew=skew, kurtosis=kurtosis, benchmark_sr=benchmark)
    return DeflatedSharpe(sr, benchmark, psr, trials, n_obs)


def min_track_record_length(
    sr: float,
    *,
    benchmark_sr: float = 0.0,
    skew: float = 0.0,
    kurtosis: float = 3.0,
    confidence: float = 0.95,
) -> int:
    """Minimum observations needed to reject ``benchmark_sr`` at ``confidence``."""
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    if sr <= benchmark_sr:
        raise ValueError("observed Sharpe must exceed the benchmark")
    variance = 1.0 - skew * sr + (kurtosis - 1.0) / 4.0 * sr * sr
    if variance <= 0:
        raise ValueError("invalid moments")
    z = _NORMAL.inv_cdf(confidence)
    return math.ceil(1.0 + variance * (z / (sr - benchmark_sr)) ** 2)
