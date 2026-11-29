"""P02 research validation harness: splits, corrections, Sharpe, costs, evidence."""

from .costs import (
    CostScenario,
    annualized_return,
    annualized_volatility,
    break_even_cost_bps,
    capacity_scenarios,
    cost_sensitivity,
    net_returns,
)
from .evidence import EvidenceEntry, NegativeResultLog, entry_hash
from .multiple_testing import (
    Correction,
    all_corrections,
    benjamini_hochberg,
    bonferroni,
    holm,
)
from .sharpe import (
    DeflatedSharpe,
    deflated_sharpe_ratio,
    expected_max_sharpe,
    min_track_record_length,
    periodic_sharpe,
    probabilistic_sharpe_ratio,
    sharpe_ratio,
)
from .splits import Fold, assert_no_leakage, fold_summary, purged_walk_forward

__all__ = [
    "CostScenario",
    "Correction",
    "DeflatedSharpe",
    "EvidenceEntry",
    "Fold",
    "NegativeResultLog",
    "all_corrections",
    "annualized_return",
    "annualized_volatility",
    "assert_no_leakage",
    "benjamini_hochberg",
    "bonferroni",
    "break_even_cost_bps",
    "capacity_scenarios",
    "cost_sensitivity",
    "deflated_sharpe_ratio",
    "entry_hash",
    "expected_max_sharpe",
    "fold_summary",
    "holm",
    "min_track_record_length",
    "net_returns",
    "periodic_sharpe",
    "probabilistic_sharpe_ratio",
    "purged_walk_forward",
    "sharpe_ratio",
]
