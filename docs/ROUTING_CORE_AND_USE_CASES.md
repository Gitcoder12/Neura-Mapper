# Routing core and practical use cases

Neura-Mapper currently provides a 3D voxel-grid routing simulation. It is not a clinical planner and is not validated for physical robot control.

## Working use cases
1. Obstacle-aware spatial navigation through blocked voxels.
2. Risk-aware routing with configurable warning-region penalties.
3. A* versus Dijkstra comparison on identical maps.
4. Search observability through expanded/discovered counts and final path cost.

Run the demo with `python examples/safe_route_demo.py` and tests with `python -m pytest -q`.

## Algorithm choices
- Implicit six-neighbour grid: generate adjacent voxels on demand instead of materializing a huge graph.
- Binary heap: priority queue for the next lowest-cost candidate.
- Hash maps: best-known costs and parent pointers.
- A*: Manhattan heuristic for six-connected movement. It remains admissible because every move costs at least 1.
- Dijkstra: zero heuristic, retained for the existing NeuroMapper API.
- Parent-pointer reconstruction: avoids copying full paths into every heap entry.

## Complexity
For V reachable voxels and E generated neighbor relations, heap-based search is O((V + E) log V) time and O(V) auxiliary memory. Since each voxel has at most six neighbors, E is O(V), giving O(V log V) worst-case time. A* may expand fewer voxels; actual gains depend on map structure.

## Compatibility
AStarRouter.find_path keeps its list/empty-list return convention. NeuroMapper.find_safest_path keeps its path/None convention. Both now share validation and routing internals.
