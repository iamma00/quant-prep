"""Multiple-testing corrections used by the validation gate.

Three corrections are provided because they answer different questions:

* Bonferroni controls the family-wise error rate under any dependence.
* Holm controls the family-wise error rate and is uniformly more powerful than
  Bonferroni.
* Benjamini-Hochberg controls the false-discovery rate under independence or
  positive dependence.

All functions preserve the input order in their output arrays.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Correction:
    method: str
    alpha: float
    pvalues: tuple[float, ...]
    adjusted: tuple[float, ...]
    rejected: tuple[bool, ...]
    threshold: float

    @property
    def rejected_count(self) -> int:
        return sum(self.rejected)


def _validate(pvalues: list[float] | tuple[float, ...], alpha: float) -> list[float]:
    values = [float(value) for value in pvalues]
    if not values:
        raise ValueError("at least one p-value is required")
    if not 0 < alpha < 1:
        raise ValueError("alpha must be between 0 and 1")
    for value in values:
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"p-value outside [0, 1]: {value}")
    return values


def bonferroni(pvalues: list[float] | tuple[float, ...], alpha: float = 0.05) -> Correction:
    values = _validate(pvalues, alpha)
    m = len(values)
    adjusted = tuple(min(1.0, value * m) for value in values)
    rejected = tuple(value <= alpha for value in adjusted)
    return Correction("bonferroni", alpha, tuple(values), adjusted, rejected, alpha / m)


def holm(pvalues: list[float] | tuple[float, ...], alpha: float = 0.05) -> Correction:
    values = _validate(pvalues, alpha)
    m = len(values)
    order = sorted(range(m), key=lambda index: (values[index], index))
    adjusted_sorted: list[float] = []
    running = 0.0
    for rank, index in enumerate(order):
        candidate = min(1.0, (m - rank) * values[index])
        running = max(running, candidate)
        adjusted_sorted.append(running)
    adjusted = [1.0] * m
    for rank, index in enumerate(order):
        adjusted[index] = adjusted_sorted[rank]
    return Correction(
        "holm",
        alpha,
        tuple(values),
        tuple(adjusted),
        tuple(value <= alpha for value in adjusted),
        alpha,
    )


def benjamini_hochberg(pvalues: list[float] | tuple[float, ...], alpha: float = 0.05) -> Correction:
    values = _validate(pvalues, alpha)
    m = len(values)
    order = sorted(range(m), key=lambda index: (values[index], index))
    adjusted = [1.0] * m
    running = 1.0
    for rank in range(m - 1, -1, -1):
        index = order[rank]
        candidate = values[index] * m / (rank + 1)
        running = min(running, candidate)
        adjusted[index] = min(1.0, running)
    rejected = tuple(value <= alpha for value in adjusted)
    cutoff_rank = max((rank for rank, index in enumerate(order) if values[index] <= alpha * (rank + 1) / m), default=-1)
    threshold = alpha * (cutoff_rank + 1) / m if cutoff_rank >= 0 else 0.0
    return Correction("benjamini-hochberg", alpha, tuple(values), tuple(adjusted), rejected, threshold)


def all_corrections(pvalues: list[float] | tuple[float, ...], alpha: float = 0.05) -> list[Correction]:
    return [bonferroni(pvalues, alpha), holm(pvalues, alpha), benjamini_hochberg(pvalues, alpha)]
