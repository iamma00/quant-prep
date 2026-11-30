"""Make the project implementations importable from the repository tests."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PATHS = [
    ROOT / "curriculum" / "projects" / "P01-order-book" / "python",
    ROOT / "curriculum" / "projects" / "P02-validation" / "python",
    ROOT / "curriculum" / "projects" / "P03-fixed-income" / "python",
    ROOT / "curriculum" / "projects" / "P04-fx-commodities" / "python",
    ROOT / "curriculum" / "projects" / "P05-execution" / "python",
    ROOT / "curriculum" / "projects" / "P11-data-pipeline" / "python",
    ROOT / "tools",
    ROOT / "curriculum",
]

for path in reversed(PATHS):
    if path.exists() and str(path) not in sys.path:
        sys.path.insert(0, str(path))
