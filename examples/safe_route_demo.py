"""Runnable use case: risk-aware route through a simulated 3D grid."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from neuro_router import NeuroMapper  # noqa: E402


def main() -> None:
    mapper = NeuroMapper((12, 10, 6), warning_cost=8)
    for y in range(10):
        if y != 7:
            mapper.classify_region((5, y, 2), 2)
    for x in range(2, 5):
        mapper.classify_region((x, 4, 2), 1)
    start, goal = (0, 0, 2), (11, 9, 2)
    path = mapper.find_safest_path(start, goal)
    if path is None:
        print("No safe route exists for this simulated map.")
        return
    print(f"Route found: {len(path) - 1} moves")
    print(f"Path: {path}")
    print(f"Search statistics: {mapper.last_search_stats}")
    print("Simulation only; not validated for clinical or physical use.")


if __name__ == "__main__":
    main()
