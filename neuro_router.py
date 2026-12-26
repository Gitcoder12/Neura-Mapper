"""Validated 3D zone map and safest-path routing compatibility API."""
from __future__ import annotations

from collections.abc import Iterable

from routing_core import Coordinate, GridRouter3D, SearchStats


class NeuroMapper:
    """3D spatial simulation; not clinically or physically validated."""

    def __init__(
        self,
        grid_size: Iterable[int] = (10, 10, 10),
        *,
        warning_cost: float = 10.0,
    ) -> None:
        self._router = GridRouter3D(grid_size, warning_cost=warning_cost)

    @property
    def grid_size(self) -> Coordinate:
        return self._router.grid_size

    @property
    def warning_cost(self) -> float:
        return self._router.warning_cost

    @property
    def zones(self) -> dict[Coordinate, int]:
        return self._router.zones

    @property
    def last_search_stats(self) -> SearchStats:
        return self._router.last_search_stats

    def classify_region(self, coord: Coordinate, classification: int) -> None:
        self._router.classify_region(coord, classification)

    def is_valid(self, coord: object) -> bool:
        return self._router.is_valid(coord)

    def get_neighbors(self, coord: Coordinate) -> list[Coordinate]:
        return self._router.get_neighbors(coord)

    def find_safest_path(
        self, start: Coordinate, end: Coordinate
    ) -> list[Coordinate] | None:
        """Run Dijkstra for minimum-risk routing; return None if unavailable."""
        return self._router.find_path(start, end, algorithm="dijkstra")
