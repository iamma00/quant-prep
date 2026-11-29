"""Purged and embargoed time-series validation splits.

The rules are deliberately conservative:

* training data is strictly before the test block;
* a purge gap of ``purge`` samples separates the end of training from the start
  of testing, because a label with a forward horizon overlaps that gap;
* after a test block ends, the next ``embargo`` samples are removed from every
  later training window.

A random K-fold split is not provided. If a diagnostic needs one, it must be
built explicitly and labelled as non-causal.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Fold:
    index: int
    train: tuple[int, ...]
    test: tuple[int, ...]

    @property
    def train_start(self) -> int:
        return self.train[0] if self.train else -1

    @property
    def train_end(self) -> int:
        return self.train[-1] if self.train else -1

    @property
    def test_start(self) -> int:
        return self.test[0] if self.test else -1

    @property
    def test_end(self) -> int:
        return self.test[-1] if self.test else -1


def purged_walk_forward(
    n_samples: int,
    train_size: int,
    test_size: int,
    *,
    purge: int = 0,
    embargo: int = 0,
    expanding: bool = False,
    test_step: int | None = None,
) -> list[Fold]:
    """Build sequential walk-forward folds with purge and embargo.

    ``train_size`` is ignored when ``expanding`` is true. Test blocks are
    contiguous. ``test_step`` (default ``test_size``) may leave gaps between
    test blocks; the samples immediately after a test block are then embargoed
    from later training windows. The function stops when a full test block
    cannot be formed.
    """
    if n_samples <= 0:
        raise ValueError("n_samples must be positive")
    if test_size <= 0:
        raise ValueError("test_size must be positive")
    if train_size <= 0 and not expanding:
        raise ValueError("train_size must be positive for a rolling window")
    if purge < 0 or embargo < 0:
        raise ValueError("purge and embargo must be non-negative")
    step = test_size if test_step is None else test_step
    if step < test_size:
        raise ValueError("test_step must be at least test_size")
    if train_size + purge >= n_samples:
        raise ValueError("training window plus purge leaves no test data")

    folds: list[Fold] = []
    previous_test_ends: list[int] = []
    test_start = train_size if not expanding else max(1, purge + 1)

    while test_start + test_size <= n_samples:
        test = tuple(range(test_start, test_start + test_size))
        train_end = test_start - purge
        train_start = 0 if expanding else max(0, test_start - train_size)
        if train_end <= train_start:
            test_start += step
            continue

        blocked: set[int] = set()
        for previous_end in previous_test_ends:
            blocked.update(range(previous_end + 1, min(n_samples, previous_end + 1 + embargo)))
        train = tuple(index for index in range(train_start, train_end) if index not in blocked)
        if train:
            folds.append(Fold(len(folds), train, test))
        previous_test_ends.append(test[-1])
        test_start += step

    if not folds:
        raise ValueError("no valid folds; reduce purge/embargo or provide more samples")
    return folds


def assert_no_leakage(folds: list[Fold], purge: int, embargo: int) -> None:
    """Raise AssertionError if a fold violates disjointness, purge or embargo."""
    if purge < 0 or embargo < 0:
        raise ValueError("purge and embargo must be non-negative")
    previous_tests: list[tuple[int, ...]] = []
    for fold in folds:
        train = set(fold.train)
        test = set(fold.test)
        if train & test:
            raise AssertionError(f"fold {fold.index}: train and test overlap")
        if not train or not test:
            raise AssertionError(f"fold {fold.index}: empty train or test")
        if max(train) >= fold.test_start - purge:
            raise AssertionError(f"fold {fold.index}: purge gap is too small")
        for previous in previous_tests:
            blocked = range(previous[-1] + 1, previous[-1] + 1 + embargo)
            if train & set(blocked):
                raise AssertionError(f"fold {fold.index}: embargoed sample in training set")
        previous_tests.append(fold.test)
        if list(fold.test) != list(range(fold.test_start, fold.test_end + 1)):
            raise AssertionError(f"fold {fold.index}: test block is not contiguous")


def fold_summary(folds: list[Fold]) -> dict[str, object]:
    return {
        "folds": len(folds),
        "first_test": folds[0].test_start,
        "last_test": folds[-1].test_end,
        "mean_train": round(sum(len(fold.train) for fold in folds) / len(folds), 2),
        "mean_test": round(sum(len(fold.test) for fold in folds) / len(folds), 2),
    }
