"""Validated 3D zone map and safest-path routing compatibility API."""
from __future__ import annotations
from typing import Iterable
from routing_core import GridRouter3D

class NeuroMapper:
    """3D spatial simulation; not clinically or physically validated."""
    def __init__(self, grid_size: Iterable[int] = (10, 10, 10), *, warning_cost: float = 10.0):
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
    def is_valid(self, coord):
        return self._router.is_valid(coord)
    def get_neighbors(self, coord):
        return self._router.get_neighbors(coord)
    def find_safest_path(self, start, end):
        """Run Dijkstra for minimum-risk routing; return None if unavailable."""
        return self._router.find_path(start, end, algorithm="dijkstra")
