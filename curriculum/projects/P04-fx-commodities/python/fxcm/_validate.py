"""Small shared validation helpers."""

from __future__ import annotations


def require_positive(name: str, value: float) -> None:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise TypeError(f"{name} must be a real number")
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {value!r}")
