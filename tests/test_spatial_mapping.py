"""Regression and end-to-end use-case tests for 3D spatial routing."""
from __future__ import annotations

import itertools
import json
import math
import os
import runpy
import subprocess
import sys
import warnings
from collections.abc import Callable
from pathlib import Path

import pytest

from neuro_router import NeuroMapper
from pathfinder import AStarRouter
from routing_core import Coordinate, GridRouter3D

REPO_ROOT = Path(__file__).resolve().parents[1]


def _assert_valid_6_connected_path(
    router: GridRouter3D | NeuroMapper | AStarRouter,
    path: list[Coordinate],
    start: Coordinate,
    goal: Coordinate,
) -> float:
    """Assert path endpoints, in-bounds validity, 6-connectivity, and return exact cost."""
    assert path[0] == start
    assert path[-1] == goal
    safe_steps = 0
    warn_steps = 0
    for idx, coord in enumerate(path):
        assert isinstance(coord, tuple) and len(coord) == 3
        assert router.is_valid(coord)
        if idx > 0:
            prev = path[idx - 1]
            manhattan = (
                abs(coord[0] - prev[0])
                + abs(coord[1] - prev[1])
                + abs(coord[2] - prev[2])
            )
            assert manhattan == 1
            if router.zones.get(coord, 0) == 1:
                warn_steps += 1
            else:
                safe_steps += 1
    return safe_steps + warn_steps * router.warning_cost


@pytest.mark.parametrize(
    "factory",
    [lambda: NeuroMapper(), lambda: AStarRouter((10, 10, 10))],
)
def test_invalid_endpoints_are_rejected(
    factory: Callable[[], NeuroMapper | AStarRouter],
) -> None:
    router = factory()
    if isinstance(router, NeuroMapper):
        assert router.find_safest_path((-1, 0, 0), (2, 2, 2)) is None
        assert router.find_safest_path((0, 0, 0), (10, 0, 0)) is None
    else:
        assert router.find_path((-1, 0, 0), (2, 2, 2)) == []
        assert router.find_path((0, 0, 0), (10, 0, 0)) == []
    assert router.last_search_stats["expanded"] == 0
    assert router.last_search_stats["discovered"] == 0
    assert router.last_search_stats["path_cost"] == math.inf


@pytest.mark.parametrize(
    "factory",
    [lambda: NeuroMapper(), lambda: AStarRouter((10, 10, 10))],
)
def test_invalid_classifications_are_rejected(
    factory: Callable[[], NeuroMapper | AStarRouter],
) -> None:
    router = factory()
    with pytest.raises(ValueError, match="coordinate"):
        router.classify_region((1, 2), 1)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="classification"):
        router.classify_region((1, 2, 3), 9)
    with pytest.raises(ValueError, match="classification"):
        router.classify_region((1, 2, 3), True)
    with pytest.raises(ValueError, match="classification"):
        router.classify_region((1, 2, 3), -1)
    with pytest.raises(ValueError, match="coordinate"):
        router.classify_region((10, 0, 0), 1)
    with pytest.raises(ValueError, match="coordinate"):
        router.classify_region((True, 0, 0), 1)


def test_dijkstra_avoids_blocked_voxels() -> None:
    mapper = NeuroMapper((3, 3, 1))
    mapper.classify_region((1, 0, 0), 2)
    path = mapper.find_safest_path((0, 0, 0), (2, 0, 0))
    assert path is not None and (1, 0, 0) not in path
    cost = _assert_valid_6_connected_path(mapper, path, (0, 0, 0), (2, 0, 0))
    assert cost == mapper.last_search_stats["path_cost"]


def test_astar_avoids_blocked_and_high_penalty_voxels() -> None:
    router = AStarRouter((3, 3, 1))
    router.classify_region((1, 0, 0), 2)
    router.classify_region((1, 1, 0), 1)
    path = router.find_path((0, 0, 0), (2, 0, 0))
    assert path and (1, 0, 0) not in path and (1, 1, 0) not in path
    cost = _assert_valid_6_connected_path(router, path, (0, 0, 0), (2, 0, 0))
    assert cost == router.last_search_stats["path_cost"] == 6.0


def test_invalid_grid_dimensions_are_rejected() -> None:
    bad_sizes: list[object] = [
        (10, 0, 10),
        (10, -1, 10),
        (10, 10),
        (10, 10, 10, 10),
        (True, 2, 2),
        (2.0, 2, 2),
        "123",
        b"123",
        None,
        itertools.count(1),
    ]
    for bad in bad_sizes:
        with pytest.raises(ValueError, match="grid_size"):
            GridRouter3D(bad)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="grid_size"):
        NeuroMapper((10, 0, 10))
    with pytest.raises(ValueError, match="grid_size"):
        AStarRouter((10, 10))


def test_astar_and_dijkstra_find_equal_optimal_cost() -> None:
    router = GridRouter3D((8, 8, 3), warning_cost=5)
    for x in range(2, 6):
        router.classify_region((x, 3, 1), 1)
    astar = router.find_path((0, 0, 1), (7, 7, 1), algorithm="astar")
    astar_cost = router.last_search_stats["path_cost"]
    dijkstra = router.find_path((0, 0, 1), (7, 7, 1), algorithm="dijkstra")
    dijkstra_cost = router.last_search_stats["path_cost"]
    assert astar is not None and dijkstra is not None
    assert astar_cost == dijkstra_cost
    assert _assert_valid_6_connected_path(router, astar, (0, 0, 1), (7, 7, 1)) == astar_cost
    assert _assert_valid_6_connected_path(router, dijkstra, (0, 0, 1), (7, 7, 1)) == dijkstra_cost


def test_start_equals_goal() -> None:
    router = AStarRouter((2, 2, 2), warning_cost=5.0)
    assert router.find_path((1, 1, 1), (1, 1, 1)) == [(1, 1, 1)]
    assert router.last_search_stats["path_cost"] == 0.0
    assert isinstance(router.last_search_stats["path_cost"], float)

    # Start == goal in a warning voxel is still valid with zero movement cost
    router.classify_region((1, 1, 1), 1)
    assert router.find_path((1, 1, 1), (1, 1, 1)) == [(1, 1, 1)]
    assert router.last_search_stats["path_cost"] == 0.0

    # Start == goal in a blocked voxel must be rejected
    router.classify_region((1, 1, 1), 2)
    assert router.find_path((1, 1, 1), (1, 1, 1)) == []
    assert router.last_search_stats["path_cost"] == math.inf


def test_warning_cost_validation_preserves_admissible_heuristic() -> None:
    for bad_cost in (0, -5, 0.99, True, False, float("nan"), float("inf"), float("-inf"), "5"):
        with pytest.raises(ValueError, match="warning_cost"):
            AStarRouter((2, 2, 2), warning_cost=bad_cost)  # type: ignore[arg-type]


def test_search_statistics_are_exposed() -> None:
    router = AStarRouter((5, 5, 5))
    assert router.find_path((0, 0, 0), (4, 4, 4))
    assert router.last_search_stats["expanded"] > 0
    assert router.last_search_stats["path_cost"] == 12.0


def test_astar_tie_breaking_avoids_full_volume_expansion_on_open_3d_grid() -> None:
    router = GridRouter3D((20, 20, 20))
    astar_path = router.find_path((0, 0, 0), (19, 19, 19), algorithm="astar")
    astar_stats = router.last_search_stats.copy()

    dijkstra_path = router.find_path((0, 0, 0), (19, 19, 19), algorithm="dijkstra")
    dijkstra_stats = router.last_search_stats.copy()

    assert astar_path is not None and dijkstra_path is not None
    assert astar_stats["path_cost"] == dijkstra_stats["path_cost"] == 57.0
    assert astar_stats["expanded"] <= 60
    assert dijkstra_stats["expanded"] == 8000


def test_3d_z_axis_detour_and_enclosed_unreachable_target() -> None:
    router = GridRouter3D((5, 5, 5))
    # Build a full 2D wall at x=2 across y=0..4, z=0..3, leaving only z=4 open
    for y in range(5):
        for z in range(4):
            router.classify_region((2, y, z), 2)

    path = router.find_path((0, 2, 0), (4, 2, 0), algorithm="astar")
    assert path is not None
    assert any(z == 4 for _, _, z in path)
    astar_cost = _assert_valid_6_connected_path(router, path, (0, 2, 0), (4, 2, 0))
    assert astar_cost == 12.0

    # Close the final z=4 slice so target is disconnected
    for y in range(5):
        router.classify_region((2, y, 4), 2)
    assert router.find_path((0, 2, 0), (4, 2, 0), algorithm="astar") is None
    assert router.last_search_stats["path_cost"] == math.inf
    assert router.last_search_stats["expanded"] > 0

    # Re-opening a single voxel restores reachability
    router.classify_region((2, 2, 2), 0)
    assert (2, 2, 2) not in router.zones
    reopened = router.find_path((0, 2, 0), (4, 2, 0), algorithm="astar")
    assert reopened is not None
    assert (2, 2, 2) in reopened
    assert _assert_valid_6_connected_path(router, reopened, (0, 2, 0), (4, 2, 0)) == 8.0


def test_3d_hollow_shell_enclosure_is_unreachable_in_both_apis() -> None:
    mapper = NeuroMapper((5, 5, 5))
    astar = AStarRouter((5, 5, 5))
    for x in range(1, 4):
        for y in range(1, 4):
            for z in range(1, 4):
                if (x, y, z) != (2, 2, 2):
                    mapper.classify_region((x, y, z), 2)
                    astar.classify_region((x, y, z), 2)

    assert mapper.find_safest_path((0, 0, 0), (2, 2, 2)) is None
    assert astar.find_path((0, 0, 0), (2, 2, 2)) == []
    assert mapper.last_search_stats["path_cost"] == math.inf
    assert astar.last_search_stats["path_cost"] == math.inf


def test_warning_cost_tradeoff_boundary_and_fractional_precision() -> None:
    # In a 3x3x1 grid from (0,0,0) to (2,0,0):
    # Direct path through (1,0,0) has 1 warning step + 1 safe step = 1 + warning_cost.
    # Detour around y=1 has 4 safe steps = 4.0.
    low_penalty = GridRouter3D((3, 3, 1), warning_cost=2.5)
    low_penalty.classify_region((1, 0, 0), 1)
    p_low = low_penalty.find_path((0, 0, 0), (2, 0, 0), algorithm="astar")
    assert p_low == [(0, 0, 0), (1, 0, 0), (2, 0, 0)]
    assert low_penalty.last_search_stats["path_cost"] == 3.5

    high_penalty = GridRouter3D((3, 3, 1), warning_cost=3.5)
    high_penalty.classify_region((1, 0, 0), 1)
    p_high = high_penalty.find_path((0, 0, 0), (2, 0, 0), algorithm="astar")
    assert p_high is not None and (1, 0, 0) not in p_high
    assert high_penalty.last_search_stats["path_cost"] == 4.0

    # Fractional warning cost over many warning steps must have exact order-invariant cost
    grid = GridRouter3D((12, 3, 1), warning_cost=1.1)
    for x in range(1, 11):
        grid.classify_region((x, 0, 0), 1)
        grid.classify_region((x, 1, 0), 2)
        grid.classify_region((x, 2, 0), 2)
    pa = grid.find_path((0, 0, 0), (11, 0, 0), algorithm="astar")
    cost_a = grid.last_search_stats["path_cost"]
    pd = grid.find_path((0, 0, 0), (11, 0, 0), algorithm="dijkstra")
    cost_d = grid.last_search_stats["path_cost"]
    assert pa is not None and pd is not None
    # 10 warning steps (10 * 1.1 = 11.0) + 1 final safe step = 12.0 exact (no float drift)
    assert cost_a == cost_d == 12.0


def test_list_coordinates_single_voxel_grid_and_invalid_algorithm() -> None:
    single = GridRouter3D((1, 1, 1))
    assert single.find_path([0, 0, 0], [0, 0, 0]) == [(0, 0, 0)]  # type: ignore[arg-type]
    assert single.get_neighbors((0, 0, 0)) == []

    router = AStarRouter((3, 3, 3), warning_cost=4.0)
    assert router.warning_cost == 4.0
    assert router.is_valid([1, 1, 1])
    assert len(router.get_neighbors((1, 1, 1))) == 6
    assert router.get_neighbors((-1, 0, 0)) == []

    with pytest.raises(ValueError, match="algorithm"):
        single.find_path((0, 0, 0), (0, 0, 0), algorithm="bfs")


def test_documented_use_case_executes_successfully(capsys: pytest.CaptureFixture[str]) -> None:
    demo_path = REPO_ROOT / "examples" / "safe_route_demo.py"
    namespace = runpy.run_path(str(demo_path), run_name="safe_route_demo_test")
    namespace["main"]()
    output = capsys.readouterr().out
    assert "Route found:" in output
    assert "Search statistics:" in output
    assert "Simulation only" in output


def test_safe_route_demo_runs_as_standalone_script(tmp_path: Path) -> None:
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "examples" / "safe_route_demo.py")],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "Route found: 20 moves" in result.stdout
    assert "Simulation only" in result.stdout


def test_headless_visualization_saves_figure_without_warnings(tmp_path: Path) -> None:
    matplotlib = pytest.importorskip("matplotlib")
    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt

    from visualize import plot_3d_path

    router = AStarRouter((6, 6, 6))
    router.classify_region((3, 3, 3), 2)
    router.classify_region((2, 2, 2), 1)
    path = router.find_path((0, 0, 0), (5, 5, 5))

    out_png = tmp_path / "route.png"
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig, _ = plot_3d_path(
            router,
            path,
            (0, 0, 0),
            (5, 5, 5),
            show=False,
            save_path=out_png,
        )
        plt.close(fig)
        fig_empty, _ = plot_3d_path(
            router,
            None,
            (0, 0, 0),
            (5, 5, 5),
            show=False,
        )
        plt.close(fig_empty)

    assert out_png.is_file() and out_png.stat().st_size > 0
    assert not caught, [str(w.message) for w in caught]


def test_visualize_cli_headless_smoke(tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    out_png = tmp_path / "cli_route.png"
    env = dict(os.environ, MPLBACKEND="Agg")
    result = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "visualize.py"),
            "--algorithm",
            "astar",
            "--no-show",
            "--save",
            str(out_png),
        ],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "Route found: 27 moves (28 waypoints)" in result.stdout
    assert "Simulation only" in result.stdout
    assert out_png.is_file() and out_png.stat().st_size > 0


def test_bci_session_schema_is_valid_json_contract() -> None:
    schema_path = REPO_ROOT / "examples" / "bci-session.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    for required_field in (
        "session_id",
        "participant_pseudonym",
        "authorization_scope",
        "source",
        "coordinate_frame",
        "coordinate_units",
        "channels",
    ):
        assert required_field in schema["required"]
