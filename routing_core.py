"""Shared, validated routing algorithms for 3D voxel grids."""
from __future__ import annotations

import heapq
import itertools
import math
from collections.abc import Iterable
from typing import TypedDict

Coordinate = tuple[int, int, int]


class SearchStats(TypedDict, total=False):
    """Typed search diagnostics returned in ``last_search_stats``."""

    algorithm: str
    expanded: int
    discovered: int
    path_cost: float


class GridRouter3D:
    """Implicit six-neighbour 3D grid router using A* or Dijkstra."""

    _DIRECTIONS: tuple[Coordinate, ...] = (
        (1, 0, 0),
        (-1, 0, 0),
        (0, 1, 0),
        (0, -1, 0),
        (0, 0, 1),
        (0, 0, -1),
    )

    def __init__(self, grid_size: Iterable[int], *, warning_cost: float = 10.0) -> None:
        if isinstance(grid_size, (str, bytes)):
            raise ValueError("grid_size must contain three positive integers")
        try:
            dimensions = tuple(itertools.islice(grid_size, 4))
        except TypeError as exc:
            raise ValueError("grid_size must contain three positive integers") from exc
        if len(dimensions) != 3 or any(
            isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in dimensions
        ):
            raise ValueError("grid_size must contain three positive integers")
        if (
            isinstance(warning_cost, bool)
            or not isinstance(warning_cost, (int, float))
            or not math.isfinite(warning_cost)
            or warning_cost < 1
        ):
            raise ValueError(
                "warning_cost must be a finite number greater than or equal to 1"
            )
        self.grid_size: Coordinate = (
            int(dimensions[0]),
            int(dimensions[1]),
            int(dimensions[2]),
        )
        self.warning_cost: float = float(warning_cost)
        self.zones: dict[Coordinate, int] = {}
        self.last_search_stats: SearchStats = {}

    def _normalize_coordinate(self, coord: object) -> Coordinate | None:
        if not isinstance(coord, (tuple, list)) or len(coord) != 3:
            return None
        x, y, z = coord
        if (
            isinstance(x, bool)
            or isinstance(y, bool)
            or isinstance(z, bool)
            or not isinstance(x, int)
            or not isinstance(y, int)
            or not isinstance(z, int)
        ):
            return None
        gx, gy, gz = self.grid_size
        if not (0 <= x < gx and 0 <= y < gy and 0 <= z < gz):
            return None
        return (int(x), int(y), int(z))

    def is_coordinate(self, coord: object) -> bool:
        return self._normalize_coordinate(coord) is not None

    def classify_region(self, coord: Coordinate, classification: int) -> None:
        normalized = self._normalize_coordinate(coord)
        if normalized is None:
            raise ValueError("coordinate must be an in-bounds 3D integer coordinate")
        if (
            isinstance(classification, bool)
            or not isinstance(classification, int)
            or classification not in (0, 1, 2)
        ):
            raise ValueError(
                "classification must be 0 (safe), 1 (warning), or 2 (blocked)"
            )
        if classification == 0:
            self.zones.pop(normalized, None)
        else:
            self.zones[normalized] = int(classification)

    def is_valid(self, coord: object) -> bool:
        normalized = self._normalize_coordinate(coord)
        return normalized is not None and self.zones.get(normalized, 0) != 2

    def get_neighbors(self, coord: Coordinate) -> list[Coordinate]:
        normalized = self._normalize_coordinate(coord)
        if normalized is None or self.zones.get(normalized, 0) == 2:
            return []
        x, y, z = normalized
        gx, gy, gz = self.grid_size
        zones = self.zones
        result: list[Coordinate] = []
        for dx, dy, dz in self._DIRECTIONS:
            nx, ny, nz = x + dx, y + dy, z + dz
            if 0 <= nx < gx and 0 <= ny < gy and 0 <= nz < gz:
                candidate = (nx, ny, nz)
                if zones.get(candidate, 0) != 2:
                    result.append(candidate)
        return result

    @staticmethod
    def _manhattan(a: Coordinate, b: Coordinate) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])

    def find_path(
        self,
        start: Coordinate,
        goal: Coordinate,
        *,
        algorithm: str = "astar",
    ) -> list[Coordinate] | None:
        if algorithm not in ("astar", "dijkstra"):
            raise ValueError("algorithm must be 'astar' or 'dijkstra'")

        zones = self.zones
        start_coord = self._normalize_coordinate(start)
        goal_coord = self._normalize_coordinate(goal)
        if (
            start_coord is None
            or goal_coord is None
            or zones.get(start_coord, 0) == 2
            or zones.get(goal_coord, 0) == 2
        ):
            self.last_search_stats = {
                "algorithm": algorithm,
                "expanded": 0,
                "discovered": 0,
                "path_cost": math.inf,
            }
            return None

        if start_coord == goal_coord:
            self.last_search_stats = {
                "algorithm": algorithm,
                "expanded": 0,
                "discovered": 1,
                "path_cost": 0.0,
            }
            return [start_coord]

        use_astar = algorithm == "astar"
        gx, gy, gz = self.grid_size
        goal_x, goal_y, goal_z = goal_coord
        warning_cost = self.warning_cost
        directions = self._DIRECTIONS

        start_h = self._manhattan(start_coord, goal_coord) if use_astar else 0
        sequence = itertools.count()
        # Heap entries: (f_score, heuristic, sequence, g_cost, safe_steps, warning_steps, coord)
        # Breaking equal-f ties on smaller heuristic guides A* toward the goal on open plateaus
        # without compromising optimality; for Dijkstra heuristic is always 0 (deterministic FIFO).
        frontier: list[tuple[float, int, int, float, int, int, Coordinate]] = [
            (float(start_h), start_h, next(sequence), 0.0, 0, 0, start_coord)
        ]
        best_cost: dict[Coordinate, float] = {start_coord: 0.0}
        parent: dict[Coordinate, Coordinate] = {}
        expanded = 0

        while frontier:
            _, _, _, cost, safe_steps, warn_steps, current = heapq.heappop(frontier)
            if cost != best_cost.get(current):
                continue
            expanded += 1
            if current == goal_coord:
                path = [goal_coord]
                while path[-1] != start_coord:
                    path.append(parent[path[-1]])
                path.reverse()
                self.last_search_stats = {
                    "algorithm": algorithm,
                    "expanded": expanded,
                    "discovered": len(best_cost),
                    "path_cost": cost,
                }
                return path

            cx, cy, cz = current
            for dx, dy, dz in directions:
                nx, ny, nz = cx + dx, cy + dy, cz + dz
                if not (0 <= nx < gx and 0 <= ny < gy and 0 <= nz < gz):
                    continue
                neighbor = (nx, ny, nz)
                zone = zones.get(neighbor, 0)
                if zone == 2:
                    continue
                if zone == 1:
                    next_safe = safe_steps
                    next_warn = warn_steps + 1
                else:
                    next_safe = safe_steps + 1
                    next_warn = warn_steps
                candidate_cost = next_safe + next_warn * warning_cost
                if candidate_cost < best_cost.get(neighbor, math.inf):
                    best_cost[neighbor] = candidate_cost
                    parent[neighbor] = current
                    h = (
                        abs(nx - goal_x) + abs(ny - goal_y) + abs(nz - goal_z)
                        if use_astar
                        else 0
                    )
                    heapq.heappush(
                        frontier,
                        (
                            candidate_cost + h,
                            h,
                            next(sequence),
                            candidate_cost,
                            next_safe,
                            next_warn,
                            neighbor,
                        ),
                    )

        self.last_search_stats = {
            "algorithm": algorithm,
            "expanded": expanded,
            "discovered": len(best_cost),
            "path_cost": math.inf,
        }
        return None
