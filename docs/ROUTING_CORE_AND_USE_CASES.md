# Routing core and practical use cases

Neura-Mapper currently provides a 3D voxel-grid routing simulation. It is not a clinical planner and is not validated for physical robot control.

## Working use cases
1. Obstacle-aware spatial navigation through blocked voxels.
2. Risk-aware routing with configurable warning-region penalties.
3. A* versus Dijkstra comparison on identical maps.
4. Search observability through expanded/discovered counts and final path cost.
5. Headless or interactive 3D route visualization via `visualize.py`.

Run the demo with `python examples/safe_route_demo.py`, tests with `pytest -q`, and headless visualization with `MPLBACKEND=Agg python visualize.py --no-show --save route.png`.

## Coordinate convention, cost model, and no-path behavior
- **Grid indexing**: `grid_size = (gx, gy, gz)` with positive integers; valid voxel coordinates `(x, y, z)` satisfy `0 <= x < gx`, `0 <= y < gy`, and `0 <= z < gz`.
- **Zone classifications**:
  - `0`: safe / open (default; stored sparsely, step cost `1.0`).
  - `1`: warning / high-risk (step cost `warning_cost`, finite number `>= 1.0`).
  - `2`: blocked / impassable (cannot be entered or used as start/goal).
- **Path cost**: `safe_steps + warning_steps * warning_cost` (computed from integer step counts to prevent floating-point addition drift across step orderings). When `start == goal` on a valid voxel, cost is `0.0` with `[start]`.
- **No-path behavior**: Invalid, out-of-bounds, blocked, or disconnected endpoints set `last_search_stats["path_cost"] = math.inf` and return `None` (`GridRouter3D.find_path` / `NeuroMapper.find_safest_path`) or `[]` (`AStarRouter.find_path`).

## Algorithm choices
- Implicit six-neighbour grid: generate adjacent voxels (`±x`, `±y`, `±z`) on demand instead of materializing a full graph.
- Binary heap: priority queue ordered by `(f_score, heuristic, sequence)`.
  - For **A***: Manhattan heuristic (`|dx| + |dy| + |dz|`) is admissible and consistent because every move costs at least `1.0`. Breaking equal-`f` ties on smaller heuristic guides search toward the goal across open 3D plateaus without compromising optimality, with deterministic FIFO `sequence` tie-breaking.
  - For **Dijkstra**: heuristic is `0` everywhere, yielding exact deterministic FIFO ordering by `g_cost`.
- Hash maps: best-known costs and parent pointers avoid copying full paths into heap entries.

## Complexity
For V reachable voxels and E generated neighbor relations, heap-based search is O((V + E) log V) time and O(V) auxiliary memory. Since each voxel has at most six neighbors, E is O(V), giving O(V log V) worst-case time. A* typically expands far fewer voxels than Dijkstra on open or lightly obstructed 3D volumes; actual gains depend on obstacle geometry.

## Compatibility
`AStarRouter.find_path` keeps its list / empty-list return convention. `NeuroMapper.find_safest_path` keeps its path / `None` convention. Both share `GridRouter3D` validation, zone storage, search stats, and routing internals.
