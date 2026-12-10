"""Regression and use-case tests for 3D routing."""
import runpy
from pathlib import Path

import pytest
from neuro_router import NeuroMapper
from pathfinder import AStarRouter
from routing_core import GridRouter3D

@pytest.mark.parametrize("factory", [lambda: NeuroMapper(), lambda: AStarRouter((10, 10, 10))])
def test_invalid_endpoints_are_rejected(factory):
    router = factory()
    if isinstance(router, NeuroMapper):
        assert router.find_safest_path((-1, 0, 0), (2, 2, 2)) is None
        assert router.find_safest_path((0, 0, 0), (10, 0, 0)) is None
    else:
        assert router.find_path((-1, 0, 0), (2, 2, 2)) == []
        assert router.find_path((0, 0, 0), (10, 0, 0)) == []

@pytest.mark.parametrize("factory", [lambda: NeuroMapper(), lambda: AStarRouter((10, 10, 10))])
def test_invalid_classifications_are_rejected(factory):
    router = factory()
    with pytest.raises(ValueError, match="coordinate"):
        router.classify_region((1, 2), 1)
    with pytest.raises(ValueError, match="classification"):
        router.classify_region((1, 2, 3), 9)
    with pytest.raises(ValueError, match="coordinate"):
        router.classify_region((10, 0, 0), 1)

def test_dijkstra_avoids_blocked_voxels():
    mapper = NeuroMapper((3, 3, 1))
    mapper.classify_region((1, 0, 0), 2)
    path = mapper.find_safest_path((0, 0, 0), (2, 0, 0))
    assert path is not None and (1, 0, 0) not in path

def test_astar_avoids_blocked_and_high_penalty_voxels():
    router = AStarRouter((3, 3, 1))
    router.classify_region((1, 0, 0), 2)
    router.classify_region((1, 1, 0), 1)
    path = router.find_path((0, 0, 0), (2, 0, 0))
    assert path and (1, 0, 0) not in path and (1, 1, 0) not in path

def test_invalid_grid_dimensions_are_rejected():
    with pytest.raises(ValueError, match="grid_size"):
        NeuroMapper((10, 0, 10))
    with pytest.raises(ValueError, match="grid_size"):
        AStarRouter((10, 10))

def test_astar_and_dijkstra_find_equal_optimal_cost():
    router = GridRouter3D((8, 8, 3), warning_cost=5)
    for x in range(2, 6):
        router.classify_region((x, 3, 1), 1)
    astar = router.find_path((0, 0, 1), (7, 7, 1), algorithm="astar")
    astar_cost = router.last_search_stats["path_cost"]
    dijkstra = router.find_path((0, 0, 1), (7, 7, 1), algorithm="dijkstra")
    dijkstra_cost = router.last_search_stats["path_cost"]
    assert astar is not None and dijkstra is not None
    assert astar_cost == dijkstra_cost

def test_start_equals_goal():
    assert AStarRouter((2, 2, 2)).find_path((1, 1, 1), (1, 1, 1)) == [(1, 1, 1)]

def test_warning_cost_preserves_admissible_heuristic():
    with pytest.raises(ValueError, match="warning_cost"):
        AStarRouter((2, 2, 2), warning_cost=0)

def test_search_statistics_are_exposed():
    router = AStarRouter((5, 5, 5))
    assert router.find_path((0, 0, 0), (4, 4, 4))
    assert router.last_search_stats["expanded"] > 0
    assert router.last_search_stats["path_cost"] == 12


def test_documented_use_case_executes_successfully(capsys):
    demo_path = Path(__file__).parents[1] / "examples" / "safe_route_demo.py"
    namespace = runpy.run_path(str(demo_path), run_name="safe_route_demo_test")
    namespace["main"]()
    output = capsys.readouterr().out
    assert "Route found:" in output
    assert "Search statistics:" in output
    assert "Simulation only" in output
