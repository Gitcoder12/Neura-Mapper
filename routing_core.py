"""Shared, validated routing algorithms for 3D voxel grids."""
from __future__ import annotations
import heapq
import itertools
import math
from typing import Iterable

Coordinate = tuple[int, int, int]


class GridRouter3D:
    """Implicit six-neighbour 3D grid router using A* or Dijkstra."""
    _DIRECTIONS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))

    def __init__(self, grid_size: Iterable[int], *, warning_cost: float = 10.0):
        try:
            dimensions = tuple(grid_size)
        except TypeError as exc:
            raise ValueError("grid_size must contain three positive integers") from exc
        if len(dimensions) != 3 or any(isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in dimensions):
            raise ValueError("grid_size must contain three positive integers")
        if isinstance(warning_cost, bool) or not isinstance(warning_cost, (int, float)) or not math.isfinite(warning_cost) or warning_cost < 1:
            raise ValueError("warning_cost must be a finite number greater than or equal to 1")
        self.grid_size: Coordinate = dimensions
        self.warning_cost = float(warning_cost)
        self.zones: dict[Coordinate, int] = {}
        self.last_search_stats: dict[str, int | float | str] = {}

    def is_coordinate(self, coord: object) -> bool:
        return (isinstance(coord, (tuple, list)) and len(coord) == 3
                and all(not isinstance(v, bool) and isinstance(v, int) for v in coord)
                and all(0 <= coord[i] < self.grid_size[i] for i in range(3)))

    def classify_region(self, coord: Coordinate, classification: int) -> None:
        if not self.is_coordinate(coord):
            raise ValueError("coordinate must be an in-bounds 3D integer coordinate")
        if isinstance(classification, bool) or not isinstance(classification, int) or classification not in (0, 1, 2):
            raise ValueError("classification must be 0 (safe), 1 (warning), or 2 (blocked)")
        key = tuple(coord)
        if classification == 0:
            self.zones.pop(key, None)
        else:
            self.zones[key] = classification

    def is_valid(self, coord: Coordinate) -> bool:
        return self.is_coordinate(coord) and self.zones.get(tuple(coord), 0) != 2

    def get_neighbors(self, coord: Coordinate) -> list[Coordinate]:
        if not self.is_valid(coord):
            return []
        result = []
        for dx, dy, dz in self._DIRECTIONS:
            candidate = (coord[0] + dx, coord[1] + dy, coord[2] + dz)
            if self.is_valid(candidate):
                result.append(candidate)
        return result

    @staticmethod
    def _manhattan(a: Coordinate, b: Coordinate) -> int:
        return sum(abs(a[i] - b[i]) for i in range(3))

    def find_path(self, start: Coordinate, goal: Coordinate, *, algorithm: str = "astar") -> list[Coordinate] | None:
        if algorithm not in ("astar", "dijkstra"):
            raise ValueError("algorithm must be 'astar' or 'dijkstra'")
        if not self.is_valid(start) or not self.is_valid(goal):
            self.last_search_stats = {"algorithm": algorithm, "expanded": 0, "discovered": 0, "path_cost": math.inf}
            return None
        start, goal = tuple(start), tuple(goal)
        if start == goal:
            self.last_search_stats = {"algorithm": algorithm, "expanded": 0, "discovered": 1, "path_cost": 0}
            return [start]

        heuristic = self._manhattan if algorithm == "astar" else lambda _a, _b: 0
        sequence = itertools.count()
        frontier = [(heuristic(start, goal), 0.0, next(sequence), start)]
        best_cost = {start: 0.0}
        parent: dict[Coordinate, Coordinate] = {}
        expanded = 0

        while frontier:
            _, cost, _, current = heapq.heappop(frontier)
            if cost != best_cost.get(current):
                continue
            expanded += 1
            if current == goal:
                path = [goal]
                while path[-1] != start:
                    path.append(parent[path[-1]])
                path.reverse()
                self.last_search_stats = {"algorithm": algorithm, "expanded": expanded, "discovered": len(best_cost), "path_cost": cost}
                return path
            for neighbor in self.get_neighbors(current):
                step = self.warning_cost if self.zones.get(neighbor, 0) == 1 else 1.0
                candidate_cost = cost + step
                if candidate_cost < best_cost.get(neighbor, math.inf):
                    best_cost[neighbor] = candidate_cost
                    parent[neighbor] = current
                    heapq.heappush(frontier, (candidate_cost + heuristic(neighbor, goal), candidate_cost, next(sequence), neighbor))

        self.last_search_stats = {"algorithm": algorithm, "expanded": expanded, "discovered": len(best_cost), "path_cost": math.inf}
        return None
