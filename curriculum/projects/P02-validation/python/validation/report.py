"""Generate a reproducible validation report from synthetic search evidence.

The demonstration is intentionally adversarial: it searches many zero-signal
strategies, picks the best in-sample Sharpe, and then subjects it to the same
gate a real strategy must pass. The expected conclusion is that the best of a
large search is not evidence of an edge.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .costs import break_even_cost_bps, capacity_scenarios, cost_sensitivity
from .multiple_testing import all_corrections
from .sharpe import (
    DeflatedSharpe,
    deflated_sharpe_ratio,
    probabilistic_sharpe_ratio,
    periodic_sharpe,
    sharpe_ratio,
)
from .splits import fold_summary, purged_walk_forward


@dataclass(frozen=True)
class ValidationReport:
    trials: int
    observations: int
    best_periodic_sr: float
    best_annual_sr: float
    psr: float
    deflated: DeflatedSharpe
    folds: dict[str, object]
    cost_rows: list[dict[str, float]]
    capacity_rows: list[dict[str, float]]
    corrections: list[dict[str, object]]
    break_even_bps: float
    decision: str
    markdown: str

    def payload(self) -> dict[str, Any]:
        return {
            "trials": self.trials,
            "observations": self.observations,
            "best_periodic_sr": self.best_periodic_sr,
            "best_annual_sr": self.best_annual_sr,
            "psr": self.psr,
            "deflated": {
                "observed_sr": self.deflated.observed_sr,
                "benchmark_sr": self.deflated.benchmark_sr,
                "psr": self.deflated.psr,
                "trials": self.deflated.trials,
                "n_obs": self.deflated.n_obs,
            },
            "folds": self.folds,
            "cost_rows": self.cost_rows,
            "capacity_rows": self.capacity_rows,
            "corrections": self.corrections,
            "break_even_bps": self.break_even_bps,
            "decision": self.decision,
        }

    def to_json(self) -> str:
        return json.dumps(self.payload(), ensure_ascii=False, indent=1, sort_keys=True)


def _money(value: float, digits: int = 4) -> str:
    return f"{value:.{digits}f}"


def build_report(
    *,
    trials: int = 200,
    observations: int = 1_000,
    seed: int = 12345,
    train_size: int = 252,
    test_size: int = 63,
    purge: int = 5,
    embargo: int = 5,
) -> ValidationReport:
    if trials < 2:
        raise ValueError("trials must be at least 2")
    if observations < 100:
        raise ValueError("observations must be at least 100")

    rng = random.Random(seed)
    trial_sharpes: list[float] = []
    trial_returns: list[list[float]] = []
    for _ in range(trials):
        returns = [rng.gauss(0.0, 0.01) for _ in range(observations)]
        trial_sharpes.append(periodic_sharpe(returns))
        trial_returns.append(returns)

    best_index = max(range(trials), key=lambda index: trial_sharpes[index])
    best_returns = trial_returns[best_index]
    best_periodic = trial_sharpes[best_index]
    best_annual = sharpe_ratio(best_returns)
    psr = probabilistic_sharpe_ratio(best_periodic, observations)
    deflated = deflated_sharpe_ratio(
        best_periodic,
        observations,
        trials,
        trial_sharpes=trial_sharpes,
    )

    folds = purged_walk_forward(
        observations,
        train_size,
        test_size,
        purge=purge,
        embargo=embargo,
        test_step=test_size,
    )
    folds_info = fold_summary(folds)

    turnover = [0.2] * observations
    cost_rows = cost_sensitivity(best_returns, turnover, [0.0, 1.0, 2.0, 5.0, 10.0])
    capacity = capacity_scenarios(
        best_returns,
        turnover,
        [10.0, 100.0, 500.0, 1_000.0],
        base_cost_bps=1.0,
        impact_bps_per_million=0.5,
    )
    capacity_rows = [
        {
            "aum_millions": row.aum_millions,
            "effective_cost_bps": row.effective_cost_bps,
            "annual_return": row.annual_return,
            "annual_volatility": row.annual_volatility,
            "net_sharpe": row.net_sharpe,
        }
        for row in capacity
    ]
    be = break_even_cost_bps(best_returns, turnover)

    # A multiple-testing illustration on a small slice of the trial p-values.
    # The p-values are deliberately naive (one-sided normal approximation) so
    # the report teaches the correction rather than pretending to be a full
    # inference engine.
    pseudo_p = [max(1e-12, min(1.0, 1.0 - probabilistic_sharpe_ratio(sr, observations))) for sr in trial_sharpes]
    corrections = [
        {
            "method": correction.method,
            "rejected": correction.rejected_count,
            "tested": len(correction.pvalues),
            "threshold": correction.threshold,
        }
        for correction in all_corrections(pseudo_p, 0.05)
    ]

    decision = "reject" if deflated.psr < 0.95 else "accept-with-caveat"

    lines = [
        "# Validation report · synthetic search demonstration",
        "",
        "This report is generated from `P02-validation` and is deliberately reproducible. "
        "It searches zero-signal strategies, selects the best in-sample result, and then applies "
        "the same gate a real strategy must pass.",
        "",
        "## Claim under test",
        "",
        f"The best of **{trials}** zero-signal trials has an annualised Sharpe of "
        f"**{_money(best_annual, 2)}** over **{observations}** observations. Is that evidence of an edge?",
        "",
        "## Design",
        "",
        f"- Observations: {observations}",
        f"- Trials searched: {trials}",
        f"- Walk-forward folds: {folds_info['folds']} (purge={purge}, embargo={embargo})",
        f"- Best trial: periodic SR {_money(best_periodic, 4)}, annualised SR {_money(best_annual, 4)}",
        "",
        "## Result",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Best annualised Sharpe | {_money(best_annual, 3)} |",
        f"| Probabilistic Sharpe vs zero | {_money(psr, 4)} |",
        f"| Expected max Sharpe from {trials} trials | {_money(deflated.benchmark_sr, 4)} |",
        f"| Deflated Sharpe probability | {_money(deflated.psr, 4)} |",
        f"| Break-even cost | {_money(be, 2)} bps |",
        f"| Decision | **{decision}** |",
        "",
        "The probabilistic Sharpe is high because it asks only whether the selected trial is "
        "different from zero. The deflated Sharpe is the relevant number: it asks whether the "
        "best result survives the search that produced it.",
        "",
        "## Walk-forward splits",
        "",
        "| Fold | Train start | Train end | Test start | Test end | Train n | Test n |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for fold in folds[:8]:
        lines.append(
            f"| {fold.index} | {fold.train_start} | {fold.train_end} | {fold.test_start} | "
            f"{fold.test_end} | {len(fold.train)} | {len(fold.test)} |"
        )
    if len(folds) > 8:
        lines.append(f"| … | | | | | | |")
        lines.append(f"*{len(folds) - 8} more folds omitted from the printed table.*")
    lines += [
        "",
        "Every training index ends at least `purge` samples before the test block. "
        "The embargo removes post-test observations from later training windows.",
        "",
        "## Cost sensitivity",
        "",
        "| Cost (bps) | Annual return | Net Sharpe |",
        "|---:|---:|---:|",
    ]
    for row in cost_rows:
        lines.append(f"| {_money(row['cost_bps'], 1)} | {_money(row['annual_return'], 4)} | {_money(row['net_sharpe'], 3)} |")
    lines += [
        "",
        "## Capacity sensitivity",
        "",
        "| AUM ($m) | Effective cost (bps) | Annual return | Net Sharpe |",
        "|---:|---:|---:|---:|",
    ]
    for row in capacity_rows:
        lines.append(
            f"| {_money(row['aum_millions'], 0)} | {_money(row['effective_cost_bps'], 1)} | "
            f"{_money(row['annual_return'], 4)} | {_money(row['net_sharpe'], 3)} |"
        )
    lines += [
        "",
        "## Multiple-testing illustration",
        "",
        "| Method | Rejected | Tested | Threshold |",
        "|---|---:|---:|---:|",
    ]
    for row in corrections:
        lines.append(f"| {row['method']} | {row['rejected']} | {row['tested']} | {_money(float(row['threshold']), 4)} |")
    lines += [
        "",
        "## Conclusion",
        "",
        f"**{decision.upper()}.** The selected trial does not clear the deflated-Sharpe gate. "
        "This is the expected result for a search over pure noise, and it is the reason the "
        "validation gate exists. A real strategy must add out-of-sample evidence, a cost model "
        "estimated from fills, a capacity estimate and a retained negative-result entry.",
        "",
        "## Reproduce",
        "",
        "```bash",
        f"PYTHONPATH=curriculum/projects/P02-validation/python python -m validation report --trials {trials} --observations {observations} --seed {seed}",
        "```",
        "",
    ]

    return ValidationReport(
        trials=trials,
        observations=observations,
        best_periodic_sr=best_periodic,
        best_annual_sr=best_annual,
        psr=psr,
        deflated=deflated,
        folds=folds_info,
        cost_rows=cost_rows,
        capacity_rows=capacity_rows,
        corrections=corrections,
        break_even_bps=be,
        decision=decision,
        markdown="\n".join(lines),
    )


def write_report(report: ValidationReport, markdown_path: str | Path, json_path: str | Path | None = None) -> None:
    markdown = Path(markdown_path)
    markdown.parent.mkdir(parents=True, exist_ok=True)
    markdown.write_text(report.markdown, encoding="utf-8", newline="\n")
    if json_path is not None:
        path = Path(json_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(report.to_json() + "\n", encoding="utf-8", newline="\n")
