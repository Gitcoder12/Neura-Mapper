"""A* routing compatibility API for validated 3D voxel grids."""
from __future__ import annotations
from typing import Iterable
from routing_core import GridRouter3D

class AStarRouter:
    """3D A* with blocked obstacles and weighted warning zones; simulation only."""
    def __init__(self, grid_size: Iterable[int], *, warning_cost: float = 10.0):
        self._router = GridRouter3D(grid_size, warning_cost=warning_cost)
    @property
    def grid_size(self):
        return self._router.grid_size
    @property
    def zones(self):
        return self._router.zones
    @property
    def last_search_stats(self):
        return self._router.last_search_stats
    def classify_region(self, coord, classification):
        self._router.classify_region(coord, classification)
    def find_path(self, start, goal) -> list[tuple[int, int, int]]:
        """Return a least-cost path, or [] for invalid/unreachable endpoints."""
        return self._router.find_path(start, goal, algorithm="astar") or []
